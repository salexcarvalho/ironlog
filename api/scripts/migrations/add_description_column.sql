-- Migration: Add description to exercises
ALTER TABLE exercises ADD COLUMN description TEXT;
