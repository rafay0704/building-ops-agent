CREATE EXTENSION IF NOT EXISTS vector;

-- One row per chunk of a company document.
-- allowed_roles is who may read it. The database enforces it, never the prompt.
CREATE TABLE chunks (
  id            serial PRIMARY KEY,
  source        text NOT NULL UNIQUE,       -- shown to the user as the citation
  content       text NOT NULL,
  allowed_roles text[] NOT NULL,
  embedding     vector(384) NOT NULL,
  tsv           tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON chunks USING gin (tsv);
