#!/usr/bin/env python3
"""Synthetic SQLite SQL-contract backend, never an Android DAO implementation."""
from __future__ import annotations
import json
from pathlib import Path
import sqlite3
import sys

IDENTITY = 'ba4eefe4bec99210a4f9ed7c2bbec73e'
COLUMNS = ('id', 'vodId', 'updateTime', 'sourceKey', 'name', 'pic')
INSERT = 'INSERT OR REPLACE INTO `vodCollect` (`id`,`vodId`,`updateTime`,`sourceKey`,`name`,`pic`) VALUES (nullif(?, 0),?,?,?,?,?)'
GET = 'select * from vodCollect where `sourceKey`=? and `vodId`=?'
DELETE = 'DELETE FROM `vodCollect` WHERE `id` = ?'
CLEAR = 'DELETE FROM vodCollect'
ALL = 'SELECT * FROM vodCollect ORDER BY updateTime DESC'
SAVED = 'SELECT EXISTS(SELECT 1 FROM vodCollect WHERE sourceKey = ? AND vodId = ?)'


def create_fixture(path, ddl, rows=(), fault=''):
    if Path(path).exists():
        raise ValueError('Fixture must be new: ' + str(path))
    db = sqlite3.connect(path, isolation_level=None)
    try:
        for sql in ddl:
            db.execute(sql)
        db.execute('PRAGMA user_version=2')
        identity_rows = [dict(id=row[0], identity_hash=row[1]) for row in db.execute('SELECT * FROM room_master_table ORDER BY id')]
        if db.execute('PRAGMA user_version').fetchone()[0] != 2 or identity_rows != [dict(id=42, identity_hash=IDENTITY)]:
            raise ValueError('Synthetic Room v2 identity contract mismatch')
        db.execute('INSERT INTO cache (`key`,data) VALUES (?,?)', ('synthetic-cache', b'cache-sentinel\x00'))
        db.execute('INSERT INTO vodRecord (id,vodId,updateTime,sourceKey,dataJson,apiUrl) VALUES (?,?,?,?,?,?)',
                   (91, 'history-id', -73, 'history-source', '{"synthetic":true}', 'https://synthetic.invalid/'))
        db.executemany(INSERT, [tuple(row[name] for name in COLUMNS) for row in rows])
        if fault == 'missing-table':
            db.execute('DROP TABLE vodCollect')
        elif fault == 'missing-column':
            db.execute('ALTER TABLE vodCollect RENAME COLUMN pic TO deliberately_missing_pic')
        elif fault == 'constraint':
            db.execute("CREATE TRIGGER synthetic_failure BEFORE INSERT ON vodCollect BEGIN SELECT RAISE(ABORT,'synthetic constraint'); END")
    finally:
        db.close()


def snapshot(db):
    def rows(sql):
        return [dict(row) for row in db.execute(sql).fetchall()]
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return dict(rows=rows('SELECT * FROM vodCollect ORDER BY id') if 'vodCollect' in tables else None,
                sequence=rows('SELECT * FROM sqlite_sequence ORDER BY name'),
                cache=[dict(key=row[0], dataHex=row[1].hex() if row[1] is not None else None)
                       for row in db.execute('SELECT * FROM cache ORDER BY `key`')],
                history=rows('SELECT * FROM vodRecord ORDER BY id'),
                schema=rows("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"),
                userVersion=db.execute('PRAGMA user_version').fetchone()[0],
                identity=rows('SELECT * FROM room_master_table ORDER BY id'))


def serve(path, fault):
    uri = Path(path).resolve().as_uri() + ('?mode=ro' if fault == 'readonly' else '?mode=rw')
    db = sqlite3.connect(uri, uri=True, isolation_level=None)
    db.row_factory = sqlite3.Row
    for line in sys.stdin:
        try:
            req = json.loads(line)
            op = req['op']
            if op == 'close':
                print('{"ok":true}', flush=True)
                break
            if op == 'snapshot':
                result = snapshot(db)
            elif op in ('begin', 'commit', 'rollback'):
                db.execute(op.upper())
                result = None
            elif op == 'query':
                cur = db.execute(req['sql'], req.get('binds', []))
                try:
                    result = [dict(row) for row in cur.fetchall()]
                finally:
                    cur.close()
            elif op == 'write':
                cur = db.execute(req['sql'], req.get('binds', []))
                try:
                    result = dict(lastId=cur.lastrowid, changed=cur.rowcount)
                finally:
                    cur.close()
            else:
                raise ValueError('Unknown bridge operation: ' + op)
            print(json.dumps(dict(ok=True, result=result), ensure_ascii=False), flush=True)
        except Exception as error:
            print(json.dumps(dict(ok=False, exception=type(error).__module__ + '.' + type(error).__name__,
                                  message=str(error)), ensure_ascii=False), flush=True)
    db.close()


if __name__ == '__main__':
    serve(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '')
