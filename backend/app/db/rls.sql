-- Row-level security: second line of defence behind service-level tenant filters.
-- The API must connect as a NON-superuser role (veriskill_app); superusers bypass RLS.

DO $$
DECLARE t text;
BEGIN
  -- strictly tenant-owned tables
  FOREACH t IN ARRAY ARRAY[
    'users','student_profiles','consents','student_skills','evidence','integrations',
    'question_banks','questions','assessments','assessment_attempts',
    'mock_drives','mock_reports','mock_rounds','learning_plans','learning_steps',
    'companies','drives','eligibility_rule_sets','eligibility_results','appeals',
    'applications','support_flags','fairness_reports','ai_recommendation_logs'
  ] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON %I', t);
    EXECUTE format($p$CREATE POLICY tenant_isolation ON %I
      USING (tenant_id::text = current_setting('app.tenant_id', true) OR current_setting('app.bypass_rls', true) = 'on')
      WITH CHECK (tenant_id::text = current_setting('app.tenant_id', true) OR current_setting('app.bypass_rls', true) = 'on')$p$, t);
  END LOOP;

  -- tables that hold global rows (tenant_id NULL) next to tenant rows
  FOREACH t IN ARRAY ARRAY['skills','job_roles','role_requirements','audit_logs'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON %I', t);
    EXECUTE format($p$CREATE POLICY tenant_isolation ON %I
      USING (tenant_id IS NULL OR tenant_id::text = current_setting('app.tenant_id', true) OR current_setting('app.bypass_rls', true) = 'on')
      WITH CHECK (tenant_id::text = current_setting('app.tenant_id', true) OR current_setting('app.bypass_rls', true) = 'on')$p$, t);
  END LOOP;
END $$;

-- Application role (change the password before production)
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'veriskill_app') THEN
    CREATE ROLE veriskill_app LOGIN PASSWORD 'veriskill_app' NOSUPERUSER NOBYPASSRLS;
  END IF;
END $$;
GRANT USAGE ON SCHEMA public TO veriskill_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO veriskill_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO veriskill_app;
-- the audit trail is append-only for the application
REVOKE UPDATE, DELETE ON audit_logs FROM veriskill_app;
