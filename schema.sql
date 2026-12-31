PRAGMA foreign_keys = ON;
PRAGMA user_version = 3;
CREATE TABLE questions (
    qid TEXT PRIMARY KEY NOT NULL,
    topic TEXT NOT NULL,
    category TEXT NOT NULL,
    added_in TEXT NOT NULL
);
CREATE TABLE prompts (
    qid TEXT NOT NULL REFERENCES questions,
    variant TEXT NOT NULL CHECK (variant IN ('A','B','C')),
    lang TEXT NOT NULL,
    prompt TEXT NOT NULL CHECK(length(trim(prompt))>0),
    PRIMARY KEY(qid,variant,lang)
) WITHOUT ROWID;
CREATE TABLE pairs (
    wide TEXT PRIMARY KEY NOT NULL REFERENCES questions,
    narrow TEXT NOT NULL UNIQUE REFERENCES questions,
    panel TEXT NOT NULL CHECK(panel IN ('core','extended')),
    CHECK(wide<>narrow)
);
CREATE TABLE runs (
    id TEXT PRIMARY KEY NOT NULL,
    bank TEXT NOT NULL,
    model TEXT NOT NULL,
    provider TEXT NOT NULL,
    client TEXT NOT NULL,
    version TEXT NOT NULL,
    effort TEXT NOT NULL,
    settings TEXT NOT NULL,
    variant TEXT NOT NULL,
    repeats INTEGER NOT NULL CHECK(repeats>0),
    note TEXT NOT NULL,
    UNIQUE(id,variant)
);
CREATE TABLE observations (
    run_id TEXT NOT NULL,
    round INTEGER NOT NULL CHECK(round>0),
    qid TEXT NOT NULL,
    variant TEXT NOT NULL,
    lang TEXT NOT NULL,
    at TEXT NOT NULL,
    raw TEXT NOT NULL,
    first TEXT NOT NULL,
    concept TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('single','multiple','invalid','error','raw_only')),
    PRIMARY KEY(run_id,round,qid,lang),
    FOREIGN KEY(run_id,variant) REFERENCES runs(id,variant),
    FOREIGN KEY(qid,variant,lang) REFERENCES prompts,
    CHECK(CASE WHEN status IN ('single','multiple') THEN length(trim(first))>0 AND length(trim(raw))>0
               ELSE first='' AND concept='' END)
) WITHOUT ROWID;
CREATE INDEX observations_by_question ON observations(qid,variant,lang,run_id);
CREATE TABLE snapshots (
    id TEXT PRIMARY KEY NOT NULL,
    protocol TEXT NOT NULL,
    protocol_sha256 TEXT NOT NULL,
    started_at TEXT NOT NULL,
    last_at TEXT NOT NULL
);
CREATE TABLE snapshot_runs (
    snapshot TEXT NOT NULL REFERENCES snapshots(id),
    run_id TEXT PRIMARY KEY NOT NULL REFERENCES runs(id),
    position INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    UNIQUE(snapshot,position)
);
CREATE VIEW timeline AS
    SELECT s.snapshot,s.position,s.run_id,r.model,r.provider,r.client,r.version,r.effort,
           r.settings,strftime('%Y-%m-%dT%H:%M:%fZ',min(julianday(o.at))) AS started_at,
           strftime('%Y-%m-%dT%H:%M:%fZ',max(julianday(o.at))) AS last_at,count(*) AS attempts,
           sum(o.status IN ('single','multiple')) AS valid,
           sum(o.status='invalid') AS invalid,sum(o.status='error') AS errors
    FROM snapshot_runs s JOIN runs r ON r.id=s.run_id
    JOIN observations o ON o.run_id=s.run_id GROUP BY s.run_id;
-- The previous numeric sequence test is summarized separately, never as first answers.
CREATE TABLE external_checks (
    id TEXT PRIMARY KEY NOT NULL,
    method TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    detector TEXT NOT NULL,
    bank_at TEXT NOT NULL,
    candidates INTEGER NOT NULL CHECK(candidates>0),
    model TEXT NOT NULL,
    effort TEXT NOT NULL,
    round INTEGER NOT NULL CHECK(round>0),
    accepted INTEGER NOT NULL CHECK(accepted>0),
    failed INTEGER NOT NULL CHECK(failed>=0),
    numbers INTEGER NOT NULL CHECK(numbers>0),
    top_model TEXT NOT NULL,
    probability REAL NOT NULL CHECK(probability BETWEEN 0 AND 1)
);
CREATE VIEW answers AS
    SELECT o.*, r.model,r.provider,r.client,r.version,r.effort,r.settings,r.bank,
           q.category,q.topic,p.prompt,coalesce(nullif(o.concept,''),o.first) AS answer
    FROM observations o JOIN runs r ON o.run_id=r.id
    JOIN questions q ON o.qid=q.qid
    JOIN prompts p ON p.qid=o.qid AND p.variant=o.variant AND p.lang=o.lang;
CREATE VIEW distribution AS
    WITH counts AS (
        SELECT run_id,model,effort,qid,topic,lang,variant,answer,count(*) AS votes
        FROM answers WHERE status IN ('single','multiple')
        GROUP BY run_id,qid,variant,lang,answer
    )
    SELECT *,sum(votes) OVER cell AS valid,1.0*votes/sum(votes) OVER cell AS share
    FROM counts WINDOW cell AS (PARTITION BY run_id,qid,variant,lang);
CREATE VIEW coverage AS
    SELECT run_id,qid,lang,variant,count(*) AS attempts,
           sum(status IN ('single','multiple')) AS valid,
           sum(status='multiple') AS multiple,sum(status='invalid') AS invalid,
           sum(status='error') AS errors, sum(status='raw_only') AS unscored
    FROM observations GROUP BY run_id,qid,lang,variant;
