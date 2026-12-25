CREATE TABLE applications (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 role_id bigint NOT NULL REFERENCES event_roles,
 user_id bigint NOT NULL REFERENCES volunteer_profiles,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected')),
 submitted_at timestamptz NOT NULL DEFAULT now(),
 decided_at timestamptz, decided_by bigint REFERENCES organizer_profiles,
 UNIQUE(role_id,user_id)
);
CREATE INDEX applications_user ON applications(user_id);
CREATE VIEW role_places AS
 SELECT id,capacity-(SELECT count(*) FROM applications WHERE role_id=r.id AND status='accepted') remaining
 FROM event_roles r;
