-- FocusSync Migration 006: Default auto_start to TRUE so breaks start directly after focus sessions

ALTER TABLE settings
ALTER COLUMN auto_start SET DEFAULT TRUE;
