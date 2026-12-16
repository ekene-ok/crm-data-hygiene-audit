-- Contacts a marketing email can reach whose personalization fields would show a placeholder.
-- The industry email reads "How {industry} teams use Ferncast" and picks a tip by {job_role}.
-- A placeholder is an industry or role of "Other", or a blank (including contacts with no company).
SELECT c.contact_id, c.lifecycle_stage, COALESCE(c.lead_source, '(no source)') AS lead_source,
       cp.industry, r.job_role,
       CASE WHEN cp.industry = 'Other' THEN 'Industry shows "Other"'
            WHEN cp.industry IS NULL THEN 'Industry blank'
            WHEN r.job_role = 'Other' THEN 'Role shows "Other"'
            ELSE 'Role blank' END AS problem
FROM contacts c
LEFT JOIN company_profiles cp USING (company_id)
LEFT JOIN contact_profiles r USING (contact_id)
WHERE c.lifecycle_stage IN ('subscriber', 'lead', 'marketingqualifiedlead', 'customer')
  AND (cp.industry IS NULL OR cp.industry = 'Other' OR r.job_role IS NULL OR r.job_role = 'Other')
ORDER BY problem, c.contact_id;
