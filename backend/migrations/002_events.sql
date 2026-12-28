CREATE TABLE events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 owner_id bigint NOT NULL REFERENCES organizer_profiles(user_id),
 title text NOT NULL, description text NOT NULL, location text NOT NULL,
 starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL,
 deadline timestamptz NOT NULL,
 status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published','cancelled')),
 CHECK(deadline<=starts_at AND starts_at<ends_at)
);
CREATE TABLE event_roles (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 event_id bigint NOT NULL REFERENCES events,
 title text NOT NULL, description text NOT NULL,
 starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL,
 capacity integer NOT NULL CHECK(capacity>0),
 experience_keyword text NOT NULL DEFAULT '',
 CHECK(starts_at<ends_at)
);
CREATE TABLE role_skills (
 role_id bigint REFERENCES event_roles, skill_id int REFERENCES skills,
 mandatory boolean NOT NULL, PRIMARY KEY(role_id,skill_id)
);
CREATE TABLE role_interests (
 role_id bigint REFERENCES event_roles, interest_id int REFERENCES interests,
 PRIMARY KEY(role_id,interest_id)
);
