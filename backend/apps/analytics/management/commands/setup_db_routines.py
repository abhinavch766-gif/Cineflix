from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Create or replace MySQL Views and Stored Procedures for CINEFLIX."

    def handle(self, *args, **options):
        if connection.vendor != "mysql":
            self.stdout.write(self.style.WARNING("Skipping MySQL routines on non-MySQL backend."))
            return

        sql_path = Path(settings.BASE_DIR) / "sql" / "views_and_procs.sql"
        raw_sql = sql_path.read_text(encoding="utf-8")

        # Execute statement by statement cleanly (handling BEGIN...END blocks)
        statements = []
        buffer = []
        in_proc = False
        for line in raw_sql.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("--"):
                continue
            buffer.append(line)
            upper = stripped.upper()
            if upper.startswith("CREATE PROCEDURE"):
                in_proc = True
            if in_proc:
                if stripped == "END;":
                    statements.append("\n".join(buffer))
                    buffer = []
                    in_proc = False
            elif stripped.endswith(";"):
                statements.append("\n".join(buffer))
                buffer = []

        if buffer:
            statements.append("\n".join(buffer))

        with connection.cursor() as cursor:
            for stmt in statements:
                cursor.execute(stmt)

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully applied {len(statements)} MySQL views/procedures."
            )
        )
