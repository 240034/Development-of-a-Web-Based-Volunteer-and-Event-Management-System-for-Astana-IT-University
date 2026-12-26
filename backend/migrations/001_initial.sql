CREATE TABLE users (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 email text UNIQUE NOT NULL CHECK(email=lower(email)),
 password_hash text NOT NULL,
 role text NOT NULL DEFAULT 'volunteer' CHECK(role IN ('volunteer','organizer','admin')),
 is_active boolean NOT NULL DEFAULT true,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE volunteer_profiles (
 user_id bigint PRIMARY KEY REFERENCES users ON DELETE CASCADE,
 first_name text NOT NULL DEFAULT '', last_name text NOT NULL DEFAULT '',
 bio text NOT NULL DEFAULT '', experience text NOT NULL DEFAULT ''
);
CREATE TABLE organizer_profiles (
 user_id bigint PRIMARY KEY REFERENCES users ON DELETE CASCADE,
 organization text NOT NULL
);
CREATE TABLE skills (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, name text UNIQUE NOT NULL);
CREATE TABLE interests (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, name text UNIQUE NOT NULL);
CREATE TABLE volunteer_skills (
 user_id bigint REFERENCES volunteer_profiles ON DELETE CASCADE,
 skill_id integer REFERENCES skills, PRIMARY KEY(user_id,skill_id)
);
CREATE TABLE volunteer_interests (
 user_id bigint REFERENCES volunteer_profiles ON DELETE CASCADE,
 interest_id integer REFERENCES interests, PRIMARY KEY(user_id,interest_id)
);
CREATE TABLE availability (
 user_id bigint REFERENCES volunteer_profiles ON DELETE CASCADE,
 day smallint CHECK(day BETWEEN 1 AND 7),
 start_time time, end_time time NOT NULL,
 PRIMARY KEY(user_id,day,start_time), CHECK(start_time<end_time)
);
INSERT INTO skills(name) VALUES ('Photography'),('Design'),('Public speaking'),('Registration desk'),('Tech support'),('First aid'),('Social media');
INSERT INTO interests(name) VALUES ('Tech'),('Eco'),('Culture'),('Sport'),('Art');
