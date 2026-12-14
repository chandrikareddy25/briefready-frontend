from pathlib import Path
import sqlite3
from contextlib import contextmanager

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "briefready.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    """Create and safely close a database connection."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create all BriefReady database tables."""

    schema = """

    CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        original_request TEXT,
        status TEXT DEFAULT 'Draft',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS source_files (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        stored_path TEXT NOT NULL,
        file_type TEXT,
        uploaded_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS requirements (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        requirement_code TEXT,
        title TEXT NOT NULL,
        description TEXT,
        requirement_type TEXT,
        priority TEXT DEFAULT 'Medium',
        source TEXT,
        status TEXT DEFAULT 'Draft',
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS clarifications (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        requirement_id TEXT,
        question TEXT NOT NULL,
        client_response TEXT,
        status TEXT DEFAULT 'Unanswered',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE,
        FOREIGN KEY (requirement_id) REFERENCES requirements(id)
            ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS brief_versions (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        version_number INTEGER NOT NULL,
        brief_content TEXT NOT NULL,
        acceptance_criteria TEXT,
        status TEXT DEFAULT 'Draft',
        created_at TEXT NOT NULL,
        UNIQUE(project_id, version_number),
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS approvals (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        brief_version_id TEXT NOT NULL,
        decision TEXT NOT NULL,
        reviewer_notes TEXT,
        decided_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE,
        FOREIGN KEY (brief_version_id) REFERENCES brief_versions(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS scope_changes (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        change_type TEXT,
        impact_description TEXT,
        status TEXT DEFAULT 'Proposed',
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS evidence (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        evidence_type TEXT NOT NULL,
        file_path TEXT,
        external_url TEXT,
        submitted_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS evidence_requirement_links (
        evidence_id TEXT NOT NULL,
        requirement_id TEXT NOT NULL,
        PRIMARY KEY (evidence_id, requirement_id),
        FOREIGN KEY (evidence_id) REFERENCES evidence(id)
            ON DELETE CASCADE,
        FOREIGN KEY (requirement_id) REFERENCES requirements(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS assessments (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        evidence_id TEXT NOT NULL,
        requirement_id TEXT NOT NULL,
        assessment_status TEXT NOT NULL,
        explanation TEXT,
        limitations TEXT,
        human_review_status TEXT DEFAULT 'Pending',
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE,
        FOREIGN KEY (evidence_id) REFERENCES evidence(id)
            ON DELETE CASCADE,
        FOREIGN KEY (requirement_id) REFERENCES requirements(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS analysis_runs (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        analysis_type TEXT NOT NULL,
        provider TEXT,
        execution_mode TEXT NOT NULL,
        status TEXT NOT NULL,
        input_hash TEXT,
        output_json TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reports (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        report_type TEXT NOT NULL,
        report_content TEXT,
        file_path TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id)
            ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_projects_status
        ON projects(status);

    CREATE INDEX IF NOT EXISTS idx_requirements_project
        ON requirements(project_id);

    CREATE INDEX IF NOT EXISTS idx_clarifications_project
        ON clarifications(project_id);

    CREATE INDEX IF NOT EXISTS idx_evidence_project
        ON evidence(project_id);

    CREATE INDEX IF NOT EXISTS idx_assessments_project
        ON assessments(project_id);

    CREATE INDEX IF NOT EXISTS idx_analysis_project
        ON analysis_runs(project_id);

    """

    with get_connection() as connection:
        connection.executescript(schema)

    print("BriefReady database initialized successfully.")
    print(f"Database location: {DATABASE_PATH}")


    
def migrate_db():
    """
    Safely extend an existing BriefReady database.
    Existing tables and records are preserved.
    """

    with get_connection() as connection:

        # 1. Add requirement lifecycle fields if missing.
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(requirements)"
            ).fetchall()
        }

        new_columns = {
            "approval_status": "TEXT DEFAULT 'Pending'",
            "updated_at": "TEXT",
            "approved_at": "TEXT",
            "approved_version_id": "TEXT",
            "is_active": "INTEGER DEFAULT 1",
        }

        for column_name, column_type in new_columns.items():
            if column_name not in existing_columns:
                connection.execute(
                    f"ALTER TABLE requirements "
                    f"ADD COLUMN {column_name} {column_type}"
                )

        # 2. Preserve original statements, clarifications
        # and AI-generated suggestions.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS source_records (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                source_type TEXT NOT NULL CHECK (
                    source_type IN (
                        'Original Client Statement',
                        'Client Clarification',
                        'AI Suggestion'
                    )
                ),
                content TEXT NOT NULL,
                clarification_id TEXT,
                analysis_run_id TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id) ON DELETE CASCADE,

                FOREIGN KEY (clarification_id)
                    REFERENCES clarifications(id) ON DELETE SET NULL,

                FOREIGN KEY (analysis_run_id)
                    REFERENCES analysis_runs(id) ON DELETE SET NULL
            )
        """)

        # 3. Connect requirements to their supporting sources.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS requirement_source_links (
                id TEXT PRIMARY KEY,
                requirement_id TEXT NOT NULL,
                source_record_id TEXT NOT NULL,
                relationship TEXT DEFAULT 'Supports',
                created_at TEXT NOT NULL,

                UNIQUE(requirement_id, source_record_id),

                FOREIGN KEY (requirement_id)
                    REFERENCES requirements(id) ON DELETE CASCADE,

                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE CASCADE
            )
        """)

        # 4. Maintain requirement change and decision history.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS requirement_history (
                id TEXT PRIMARY KEY,
                requirement_id TEXT NOT NULL,
                action TEXT NOT NULL,
                previous_value TEXT,
                new_value TEXT,
                changed_by TEXT DEFAULT 'System',
                change_reason TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (requirement_id)
                    REFERENCES requirements(id) ON DELETE CASCADE
            )
        """)

        # 5. Store ambiguities, missing information
        # and potential contradictions.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS analysis_findings (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                finding_type TEXT NOT NULL CHECK (
                    finding_type IN (
                        'Ambiguity',
                        'Missing Information',
                        'Contradiction'
                    )
                ),
                title TEXT NOT NULL,
                description TEXT,
                source_record_id TEXT,
                related_finding_id TEXT,
                severity TEXT DEFAULT 'Medium',
                status TEXT DEFAULT 'Open',
                resolution_note TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id) ON DELETE CASCADE,

                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE SET NULL,

                FOREIGN KEY (related_finding_id)
                    REFERENCES analysis_findings(id) ON DELETE SET NULL
            )
        """)

        # 6. Store expected project deliverables individually.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS deliverables (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                source_record_id TEXT,
                status TEXT DEFAULT 'Proposed',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id) ON DELETE CASCADE,

                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE SET NULL
            )
        """)

        # 7. Store project constraints individually.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS project_constraints (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                constraint_type TEXT NOT NULL,
                description TEXT NOT NULL,
                source_record_id TEXT,
                status TEXT DEFAULT 'Identified',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id) ON DELETE CASCADE,

                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE SET NULL
            )
        """)

        # 8. Add indexes for frequently accessed records.
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_source_records_project
            ON source_records(project_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_requirement_sources_requirement
            ON requirement_source_links(requirement_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_requirement_history_requirement
            ON requirement_history(requirement_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_findings_project_status
            ON analysis_findings(project_id, status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_deliverables_project
            ON deliverables(project_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_constraints_project
            ON project_constraints(project_id)
        """)

    print("BriefReady database migration completed successfully.")

def migrate_db_v2():
    """
    Extend BriefReady with assumption findings, clarification response
    history, multi-source finding links, and scope-change requirement links.

    Existing records are preserved. All migration statements run while
    the database connection is open. The function is safe to run again.
    """
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        # Temporarily disable foreign-key enforcement for the table rebuild.
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN")

        # Rebuild analysis_findings to include Assumption.
        connection.execute("""
            CREATE TABLE analysis_findings_new (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                finding_type TEXT NOT NULL CHECK (
                    finding_type IN (
                        'Ambiguity',
                        'Missing Information',
                        'Contradiction',
                        'Assumption'
                    )
                ),
                title TEXT NOT NULL,
                description TEXT,
                source_record_id TEXT,
                related_finding_id TEXT,
                severity TEXT DEFAULT 'Medium',
                status TEXT DEFAULT 'Open',
                resolution_note TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (project_id)
                    REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE SET NULL,
                FOREIGN KEY (related_finding_id)
                    REFERENCES analysis_findings_new(id) ON DELETE SET NULL
            )
        """)

        # Preserve all existing finding records.
        connection.execute("""
            INSERT INTO analysis_findings_new (
                id, project_id, finding_type, title, description,
                source_record_id, related_finding_id, severity,
                status, resolution_note, created_at, updated_at
            )
            SELECT
                id, project_id, finding_type, title, description,
                source_record_id, related_finding_id, severity,
                status, resolution_note, created_at, updated_at
            FROM analysis_findings
        """)

        connection.execute("DROP TABLE analysis_findings")
        connection.execute("""
            ALTER TABLE analysis_findings_new
            RENAME TO analysis_findings
        """)

        # Recreate the index dropped with the previous table.
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_findings_project_status
            ON analysis_findings(project_id, status)
        """)

        # Link multiple source statements to one finding.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS analysis_finding_sources (
                id TEXT PRIMARY KEY,
                finding_id TEXT NOT NULL,
                source_record_id TEXT NOT NULL,
                relationship TEXT DEFAULT 'Supports',
                created_at TEXT NOT NULL,
                UNIQUE (finding_id, source_record_id),
                FOREIGN KEY (finding_id)
                    REFERENCES analysis_findings(id) ON DELETE CASCADE,
                FOREIGN KEY (source_record_id)
                    REFERENCES source_records(id) ON DELETE CASCADE
            )
        """)

        # Preserve every edited client clarification response.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS clarification_history (
                id TEXT PRIMARY KEY,
                clarification_id TEXT NOT NULL,
                previous_response TEXT,
                new_response TEXT,
                changed_by TEXT DEFAULT 'User',
                change_reason TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (clarification_id)
                    REFERENCES clarifications(id) ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_finding_sources_finding
            ON analysis_finding_sources(finding_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_clarification_history
            ON clarification_history(clarification_id)
        """)

        # Add requirement_id to existing scope_changes tables if missing.
        existing_scope_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(scope_changes)"
            ).fetchall()
        }

        if "requirement_id" not in existing_scope_columns:
            connection.execute("""
                ALTER TABLE scope_changes
                ADD COLUMN requirement_id TEXT
            """)

        connection.commit()
        print("BriefReady database migration v2 completed successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def migrate_db_v3():
    """Connect analysis findings with clarification questions."""

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS finding_clarification_links (
                id TEXT PRIMARY KEY,
                finding_id TEXT NOT NULL,
                clarification_id TEXT NOT NULL,
                relationship TEXT DEFAULT 'Addresses',
                created_at TEXT NOT NULL,

                FOREIGN KEY (finding_id)
                    REFERENCES analysis_findings(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (clarification_id)
                    REFERENCES clarifications(id)
                    ON DELETE CASCADE,

                UNIQUE (finding_id, clarification_id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_finding_clarification_finding
            ON finding_clarification_links(finding_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_finding_clarification_question
            ON finding_clarification_links(clarification_id)
        """)

    print("Database migration v3 completed successfully.")

if __name__ == "__main__":
    init_db()
    migrate_db()
    migrate_db_v2()
    migrate_db_v3()