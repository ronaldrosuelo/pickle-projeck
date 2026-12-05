-- Initial database schema for Pickle Flow multi-tenant system
-- Run this in Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ===========================
-- CLUBS TABLE
-- ===========================
CREATE TABLE clubs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  theme JSONB DEFAULT '{
    "primary_color": "#7dd3fc",
    "secondary_color": "#c4b5fd",
    "background": "#1e1b4b",
    "logo_url": null
  }'::jsonb,
  created_at TIMESTAMP DEFAULT NOW()
);

-- ===========================
-- USER PROFILES TABLE
-- ===========================
CREATE TABLE user_profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  club_id UUID REFERENCES clubs(id) ON DELETE SET NULL,
  role TEXT DEFAULT 'user' CHECK (role IN ('user', 'admin', 'super_admin')),
  display_name TEXT,
  avatar_url TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- ===========================
-- AUDIT LOGS TABLE
-- ===========================
CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  club_id UUID REFERENCES clubs(id),
  user_id UUID REFERENCES auth.users(id),
  action TEXT NOT NULL,
  details JSONB DEFAULT '{}'::jsonb,
  ip_address TEXT,
  user_agent TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- ===========================
-- INDEXES
-- ===========================
CREATE INDEX idx_audit_logs_club ON audit_logs(club_id, created_at DESC);
CREATE INDEX idx_audit_logs_user ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action, created_at DESC);
CREATE INDEX idx_user_profiles_club ON user_profiles(club_id);

-- ===========================
-- ROW LEVEL SECURITY (RLS)
-- ===========================
ALTER TABLE clubs ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Policy: Users can view their own club
CREATE POLICY "Users can view their own club" ON clubs
  FOR SELECT USING (
    id IN (SELECT club_id FROM user_profiles WHERE id = auth.uid())
  );

-- Policy: Users can view their own profile
CREATE POLICY "Users can view their own profile" ON user_profiles
  FOR SELECT USING (auth.uid() = id);

-- Policy: Admins can view all profiles
CREATE POLICY "Admins can view all profiles" ON user_profiles
  FOR SELECT USING (
    EXISTS (
      SELECT 1 FROM user_profiles 
      WHERE id = auth.uid() 
      AND role IN ('admin', 'super_admin')
    )
  );

-- Policy: Admins can view all logs
CREATE POLICY "Admins can view all logs" ON audit_logs
  FOR SELECT USING (
    EXISTS (
      SELECT 1 FROM user_profiles 
      WHERE id = auth.uid() 
      AND role IN ('admin', 'super_admin')
    )
  );

-- ===========================
-- SEED DATA (Optional demo club)
-- ===========================
INSERT INTO clubs (slug, name, theme) VALUES
  ('demo-club', 'Demo Pickleball Club', '{
    "primary_color": "#10b981",
    "secondary_color": "#3b82f6",
    "background": "#1e293b",
    "logo_url": null
  }');
