import unittest
import sys
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store import _PostgresConnection, _PostgresCursor, _PostgresRow, _postgres_sql, lock_sql
from tools.import_sqlite_to_postgres import TABLE_ORDER, _sort_rows_by_keys, import_action, verify_exact
from tools.postgres_migrate import TABLES as MIGRATION_TABLES, VERSION as MIGRATION_VERSION, verify as verify_postgres_migration

class _FakeResult:
    def __init__(self, rows):
        self.rows = rows
    def fetchone(self):
        return self.rows[0] if self.rows else None
    def fetchall(self):
        return self.rows

class _MigrationVerificationDB:
    def __init__(self, data_api_usage):
        self.data_api_usage = data_api_usage
    def execute(self, sql, params=()):
        if 'information_schema.columns' in sql:
            rows = [
                _PostgresRow(('table_name', 'column_name'), (table, column))
                for table, columns in MIGRATION_TABLES.items()
                for column in columns
            ]
        elif 'schema_migrations' in sql:
            rows = [_PostgresRow(('version',), (MIGRATION_VERSION,))]
        elif 'has_schema_privilege' in sql:
            rows = [_PostgresRow(
                ('anon_usage', 'authenticated_usage', 'service_role_usage'),
                self.data_api_usage,
            )]
        elif 'relrowsecurity' in sql:
            rows = [_PostgresRow(('relrowsecurity',), (True,)) for _ in MIGRATION_TABLES]
        else:
            raise AssertionError('Unexpected migration verification query')
        return _FakeResult(rows)

class PostgresStorageTests(unittest.TestCase):
    def test_postgres_sql_qualifies_private_tables_and_adapts_parameters(self):
        sql = _postgres_sql(
            'BEGIN IMMEDIATE; SELECT s.id FROM sessions s JOIN shared_members m '
            'ON m.meeting=s.id WHERE s.id=? AND m.guest=?'
        )
        self.assertIn('BEGIN;', sql)
        self.assertIn('FROM campus_meet.sessions', sql)
        self.assertIn('JOIN campus_meet.shared_members', sql)
        self.assertTrue(sql.endswith('s.id=%s AND m.guest=%s'))

    def test_postgres_rows_keep_sqlite_name_and_position_access(self):
        row = _PostgresRow(('id', 'value'), ('abc', 7))
        self.assertEqual(row['id'], row[0])
        self.assertEqual(row['value'], row[1])
        self.assertEqual(dict(row), {'id': 'abc', 'value': 7})

    def test_postgres_cursor_iteration_yields_every_row(self):
        class FakeCursor:
            description = (SimpleNamespace(name='id'),)
            def __iter__(self):
                return iter((('first',), ('second',)))
        rows = list(_PostgresCursor(FakeCursor()))
        self.assertEqual([row['id'] for row in rows], ['first', 'second'])

    def test_postgres_queries_decode_results_in_binary_format(self):
        class FakeConnection:
            def execute(self, sql, params, binary=False):
                self.binary = binary
                return SimpleNamespace(description=())
        connection = FakeConnection()
        _PostgresConnection(None, connection).execute('SELECT 1')
        self.assertTrue(connection.binary)

    def test_postgres_row_locks_preserve_serialized_write_boundaries(self):
        with patch.dict(os.environ, {'CAMPUS_MEET_STORAGE': 'postgres'}):
            query = _postgres_sql(lock_sql('SELECT id FROM sessions WHERE id=?'))
            self.assertEqual(query, 'SELECT id FROM campus_meet.sessions WHERE id=%s FOR UPDATE')
        with patch.dict(os.environ, {'CAMPUS_MEET_STORAGE': 'sqlite'}):
            self.assertEqual(lock_sql('SELECT id FROM sessions WHERE id=?'), 'SELECT id FROM sessions WHERE id=?')

    def test_import_only_runs_for_empty_or_exactly_matching_target(self):
        empty = {table: [] for table in TABLE_ORDER}
        source = {**empty, 'sessions': [('legacy-id', None)]}
        self.assertEqual(import_action(source, empty), 'import')
        self.assertEqual(import_action(source, source), 'already_identical')
        partial = {**empty, 'sessions': [('different-id', None)]}
        with self.assertRaisesRegex(RuntimeError, 'incompatible or partial'):
            import_action(source, partial)

    def test_import_rows_use_primary_key_order_independent_of_database_collation(self):
        rows = [('z-node', 'last'), ('a-node', 'first')]
        self.assertEqual(
            _sort_rows_by_keys('nodes', rows, ('id', 'payload')),
            [('a-node', 'first'), ('z-node', 'last')],
        )

    def test_import_verification_identifies_mismatching_table_without_values(self):
        source = {table: [] for table in TABLE_ORDER}
        target = {table: [] for table in TABLE_ORDER}
        source['sessions'] = [('private-id',)]
        with self.assertRaisesRegex(RuntimeError, 'failed for table sessions'):
            verify_exact(source, target)

    def test_migration_verification_reads_postgres_privilege_values(self):
        result = verify_postgres_migration(_MigrationVerificationDB((False, False, False)))
        self.assertTrue(result['data_api_roles_denied'])
        with self.assertRaisesRegex(RuntimeError, 'Data API role'):
            verify_postgres_migration(_MigrationVerificationDB((False, True, False)))

if __name__ == '__main__':
    unittest.main()
