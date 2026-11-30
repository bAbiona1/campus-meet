import unittest
import sys
import os
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store import _PostgresRow, _postgres_sql, lock_sql
from tools.import_sqlite_to_postgres import TABLE_ORDER, import_action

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

if __name__ == '__main__':
    unittest.main()
