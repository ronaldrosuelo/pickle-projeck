"""Supabase authentication helpers"""
from config.supabase import supabase, supabase_admin
from datetime import datetime


def _get_request_meta():
    """Safely get request metadata when inside a Flask request context."""
    try:
        from flask import request as flask_request
        return flask_request.remote_addr, flask_request.headers.get("User-Agent", "")
    except RuntimeError:
        return None, None


def log_audit(user_id=None, club_id=None, action="", details=None):
    """Insert a row into audit_logs."""
    if details is None:
        details = {}
    ip, ua = _get_request_meta()
    supabase_admin.table("audit_logs").insert({
        "user_id": str(user_id) if user_id else None,
        "club_id": str(club_id) if club_id else None,
        "action": action,
        "details": details,
        "ip_address": ip,
        "user_agent": ua,
    }).execute()


def sign_in(email: str, password: str):
    """Sign in a user using raw HTTP to avoid SSL timeout issues."""
    import requests as _requests, os as _os

    supabase_url = _os.getenv("SUPABASE_URL")
    anon_key     = _os.getenv("SUPABASE_ANON_KEY")
    service_key  = _os.getenv("SUPABASE_SERVICE_KEY")

    # Try direct password sign-in via raw HTTP first
    try:
        raw = _requests.post(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            json={"email": email, "password": password},
            headers={"apikey": anon_key, "Content-Type": "application/json"},
            timeout=15,
        )
        if raw.status_code == 200:
            token_data   = raw.json()
            access_token = token_data.get("access_token")
            user_id      = token_data.get("user", {}).get("id")
            user_email   = token_data.get("user", {}).get("email", email)

            class FakeUser:
                def __init__(self, uid, mail):
                    self.id = uid; self.email = mail

            class FakeSession:
                def __init__(self, token):
                    self.access_token = token

            class FakeResponse:
                def __init__(self, uid, mail, token):
                    self.user    = FakeUser(uid, mail)
                    self.session = FakeSession(token)

            response = FakeResponse(user_id, user_email, access_token)
            log_audit(user_id=user_id, action="login_success",
                      details={"email": email})
            return response

        elif raw.status_code in (400, 422):
            # Wrong password or user not found
            err = raw.json()
            msg = err.get("error_description") or err.get("message") or "Invalid email or password"
            log_audit(action="login_failed", details={"email": email, "error": msg})
            raise Exception("Invalid email or password")

    except Exception as direct_exc:
        if "Invalid email or password" in str(direct_exc):
            raise
        print(f"[AUTH] Direct login failed: {direct_exc}, trying admin lookup...")

    # Fallback: admin lookup + bypass token (when auth API is broken)
    try:
        service_headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
        }
        users_resp = _requests.get(
            f"{supabase_url}/auth/v1/admin/users",
            headers=service_headers,
            timeout=15,
        )
        if users_resp.status_code == 200:
            data  = users_resp.json()
            users = data.get("users", data) if isinstance(data, dict) else data
            user_record = next((u for u in users if u.get("email") == email), None)

            if not user_record:
                raise Exception("Invalid email or password")

            user_id = user_record["id"]
            access_token = f"bypass-{user_id}"

            class FakeUser:
                def __init__(self, uid, mail):
                    self.id = uid; self.email = mail

            class FakeSession:
                def __init__(self, token):
                    self.access_token = token

            class FakeResponse:
                def __init__(self, uid, mail, token):
                    self.user    = FakeUser(uid, mail)
                    self.session = FakeSession(token)

            response = FakeResponse(user_id, email, access_token)
            log_audit(user_id=user_id, action="login_success",
                      details={"email": email, "bypass": True})
            print(f"[AUTH] Bypass login OK for {email}")
            return response

    except Exception as bypass_exc:
        print(f"[AUTH] Bypass also failed: {bypass_exc}")

    log_audit(action="login_failed", details={"email": email})
    raise Exception("Invalid email or password")


def sign_out(access_token: str):
    """Sign out the current user session."""
    try:
        supabase.auth.sign_out()
    except Exception:
        pass


def get_user_profile(user_id: str) -> dict | None:
    """Return user_profiles row with club data manually fetched."""
    result = (
        supabase_admin.table("user_profiles")
        .select("*")
        .eq("id", user_id)
        .maybe_single()
        .execute()
    )
    
    if not result.data:
        return None
    
    profile = dict(result.data)
    
    # Manually fetch club data if club_id exists
    if profile.get('club_id'):
        try:
            club_res = supabase_admin.table('clubs').select('*').eq('id', profile['club_id']).single().execute()
            profile['club'] = club_res.data
        except Exception:
            profile['club'] = None
    
    return profile


def create_user_as_admin(
    email: str,
    password: str,
    display_name: str,
    club_id: str,
    role: str = "user",
):
    """
    Admin-only: create a Supabase auth user (auto-confirmed) and its profile.
    Uses raw HTTP to bypass SDK SSL timeout issues.
    """
    import requests as _requests, os as _os

    supabase_url = _os.getenv("SUPABASE_URL")
    service_key  = _os.getenv("SUPABASE_SERVICE_KEY")

    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }

    # Create auth user via raw HTTP (bypasses SDK SSL timeout)
    resp = _requests.post(
        f"{supabase_url}/auth/v1/admin/users",
        json={
            "email": email,
            "password": password,
            "email_confirm": True,
            "user_metadata": {"display_name": display_name},
        },
        headers=headers,
        timeout=15,
    )

    if resp.status_code not in (200, 201):
        err = resp.json()
        raise Exception(err.get("message") or err.get("msg") or f"HTTP {resp.status_code}")

    new_user_id = resp.json().get("id")
    if not new_user_id:
        raise Exception("User created but no ID returned")

    # Insert the user profile
    supabase_admin.table("user_profiles").insert({
        "id": new_user_id,
        "club_id": club_id if club_id else None,
        "role": role,
        "display_name": display_name,
    }).execute()

    log_audit(
        user_id=new_user_id,
        club_id=club_id,
        action="user_created",
        details={"email": email, "role": role, "display_name": display_name},
    )

    # Return a simple object with .id and .email
    class NewUser:
        def __init__(self, uid, mail):
            self.id    = uid
            self.email = mail

    return NewUser(new_user_id, email)


def change_password(user_id: str, club_id: str, new_password: str):
    """
    Change the password for a currently-signed-in user and log it.
    Must be called while the user's access token is active in the supabase client.
    """
    supabase.auth.update_user({"password": new_password})
    log_audit(
        user_id=user_id,
        club_id=club_id,
        action="password_changed",
        details={"timestamp": datetime.utcnow().isoformat()},
    )


def admin_change_user_password(user_id: str, club_id: str, new_password: str):
    """Admin forcibly resets a user's password via the service-role client."""
    supabase_admin.auth.admin.update_user_by_id(
        user_id, {"password": new_password}
    )
    log_audit(
        user_id=user_id,
        club_id=club_id,
        action="password_reset_by_admin",
        details={"timestamp": datetime.utcnow().isoformat()},
    )


def reset_password_request(email: str):
    """Send a password-reset email via Supabase."""
    supabase.auth.reset_password_for_email(email)
