from sqlalchemy import inspect


def upgrade_club_manager_schema(engine):
    inspector = inspect(engine)
    if "clubs" not in inspector.get_table_names():
        return

    manager_column = next(
        column for column in inspector.get_columns("clubs") if column["name"] == "manager_id"
    )
    has_unique_manager = any(
        constraint.get("column_names") == ["manager_id"]
        for constraint in inspector.get_unique_constraints("clubs")
    ) or any(
        index.get("column_names") == ["manager_id"] and index.get("unique")
        for index in inspector.get_indexes("clubs")
    )
    has_unique_name = any(
        constraint.get("column_names") == ["name"]
        for constraint in inspector.get_unique_constraints("clubs")
    ) or any(
        index.get("column_names") == ["name"] and index.get("unique")
        for index in inspector.get_indexes("clubs")
    )

    if not manager_column["nullable"] and engine.dialect.name == "sqlite":
        _upgrade_sqlite_clubs(engine)
        return

    with engine.begin() as connection:
        if not manager_column["nullable"]:
            if engine.dialect.name != "postgresql":
                raise RuntimeError(
                    f"Club manager schema upgrade is unsupported for {engine.dialect.name}."
                )
            connection.exec_driver_sql(
                "ALTER TABLE clubs ALTER COLUMN manager_id DROP NOT NULL"
            )
        if not has_unique_manager:
            connection.exec_driver_sql(
                "CREATE UNIQUE INDEX uq_clubs_manager ON clubs (manager_id)"
            )
        if not has_unique_name:
            connection.exec_driver_sql(
                "CREATE UNIQUE INDEX uq_clubs_name ON clubs (name)"
            )


def _upgrade_sqlite_clubs(engine):
    raw_connection = engine.raw_connection()
    cursor = raw_connection.cursor()
    foreign_keys_enabled = cursor.execute("PRAGMA foreign_keys").fetchone()[0]
    try:
        cursor.execute("PRAGMA foreign_keys=OFF")
        cursor.execute("BEGIN")
        cursor.execute(
            """
            CREATE TABLE clubs_new (
                id INTEGER NOT NULL PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                description TEXT,
                manager_id INTEGER,
                CONSTRAINT uq_clubs_manager UNIQUE (manager_id),
                CONSTRAINT uq_clubs_name UNIQUE (name),
                FOREIGN KEY(manager_id) REFERENCES users (id)
            )
            """
        )
        cursor.execute(
            """
            INSERT INTO clubs_new (id, name, description, manager_id)
            SELECT id, name, description, manager_id FROM clubs
            """
        )
        cursor.execute("DROP TABLE clubs")
        cursor.execute("ALTER TABLE clubs_new RENAME TO clubs")
        raw_connection.commit()
    except Exception:
        raw_connection.rollback()
        raise
    finally:
        if foreign_keys_enabled:
            cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        raw_connection.close()


def upgrade_account_and_club_schema(engine):
    inspector = inspect(engine)

    if "clubs" in inspector.get_table_names():
        club_columns = {column["name"] for column in inspector.get_columns("clubs")}
        upgrades = []
        if "president_name" not in club_columns:
            upgrades.append("ALTER TABLE clubs ADD COLUMN president_name VARCHAR(120)")
        if "vice_president_name" not in club_columns:
            upgrades.append("ALTER TABLE clubs ADD COLUMN vice_president_name VARCHAR(120)")
        if "board_members" not in club_columns:
            upgrades.append(
                "ALTER TABLE clubs ADD COLUMN board_members JSON NOT NULL DEFAULT '[]'"
            )
        if "logo_path" not in club_columns:
            upgrades.append("ALTER TABLE clubs ADD COLUMN logo_path VARCHAR(255)")
        if "banner_path" not in club_columns:
            upgrades.append("ALTER TABLE clubs ADD COLUMN banner_path VARCHAR(255)")
        if upgrades:
            with engine.begin() as connection:
                for statement in upgrades:
                    connection.exec_driver_sql(statement)
