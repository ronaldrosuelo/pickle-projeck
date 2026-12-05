"""Route decorators for authentication and role checks."""
from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please sign in to access this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please sign in.", "error")
            return redirect(url_for("login"))
        user = session["user"]
        if user.get("role") not in ("admin", "super_admin"):
            flash("Admin access required.", "error")
            # Redirect non-admins to their club app
            if user.get("club_slug"):
                return redirect(url_for("app_index", club_slug=user["club_slug"]))
            else:
                return redirect(url_for("landing"))
        return f(*args, **kwargs)
    return decorated
