#!/usr/bin/env python3
"""Room-v2-shaped disposable SQLite fixtures for history tests; never Android DAO_Impl."""
from __future__ import annotations
import json
from pathlib import Path
import sqlite3
import sys

IDENTITY = 'ba4eefe4bec99210a4f9ed7c2bbec73e'
GET = 'select * from vodRecord where apiUrl=? and `sourceKey`=? and `vodId`=?'
ALL = 'select * from vodRecord where apiUrl=? order by updateTime desc, id desc limit ?'
INSERT = 'INSERT OR REPLACE INTO `vodRecord` (`id`,`vodId`,`updateTime`,`sourceKey`,`dataJson`,`apiUrl`) VALUES (nullif(?, 0),?,?,?,?,?)'
DELETE_ID = 'DELETE FROM `vodRecord` WHERE `id` = ?'
DELETE_KEY = 'DELETE FROM vodRecord WHERE apiUrl=? AND sourceKey=? AND vodId=?'
DELETE_ALL = 'DELETE FROM vodRecord WHERE apiUrl=?'
COLUMNS = ('id','vodId','updateTime','sourceKey','dataJson','apiUrl')
MISSING = object()


def create_fixture(path, ddl, rows=()):
    path = Path(path)
    if path.exists():
        raise ValueError('Fixture must be new: ' + str(path))
    db = sqlite3.connect(path, isolation_level=None)
    try:
        for statement in ddl:
            db.execute(statement)
        db.execute('PRAGMA user_version=2')
        identity = [dict(id=r[0], identity_hash=r[1]) for r in db.execute('SELECT * FROM room_master_table ORDER BY id')]
        if db.execute('PRAGMA user_version').fetchone()[0] != 2 or identity != [dict(id=42, identity_hash=IDENTITY)]:
            raise ValueError('Synthetic Room v2 identity contract mismatch')
        db.execute('INSERT INTO cache (`key`,data) VALUES (?,?)', ('synthetic-cache', b'cache-sentinel\0'))
        db.execute('INSERT INTO vodCollect (id,vodId,updateTime,sourceKey,name,pic) VALUES (?,?,?,?,?,?)',
                   (71,'collect-sentinel',-17,'collect-source','keep','pic'))
        db.executemany(INSERT, [tuple(row[k] for k in COLUMNS) for row in rows])
    finally:
        db.close()


def snapshot(db):
    def rows(query): return [dict(row) for row in db.execute(query).fetchall()]
    return dict(history=rows('SELECT * FROM vodRecord ORDER BY id'),
                collection=rows('SELECT * FROM vodCollect ORDER BY id'),
                cache=[dict(key=r[0], dataHex=r[1].hex() if r[1] is not None else None) for r in db.execute('SELECT * FROM cache ORDER BY `key`')],
                schema=rows("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"),
                userVersion=db.execute('PRAGMA user_version').fetchone()[0],
                identity=rows('SELECT * FROM room_master_table ORDER BY id'))


def serve(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=rw', uri=True, isolation_level=None)
    db.row_factory = sqlite3.Row
    for line in sys.stdin:
        try:
            request = json.loads(line); op = request['op']
            if op == 'close':
                print('{"ok":true}', flush=True); break
            if op in ('begin','commit','rollback'):
                db.execute(op.upper()); result = None
            elif op == 'snapshot': result = snapshot(db)
            elif op == 'query':
                cursor = db.execute(request['sql'], request.get('binds', []))
                try: result = [dict(row) for row in cursor.fetchall()]
                finally: cursor.close()
            elif op == 'write':
                cursor = db.execute(request['sql'], request.get('binds', []))
                try: result = dict(lastId=cursor.lastrowid, changed=cursor.rowcount)
                finally: cursor.close()
            else: raise ValueError('Unknown bridge operation: ' + op)
            print(json.dumps(dict(ok=True,result=result), ensure_ascii=False), flush=True)
        except Exception as error:
            print(json.dumps(dict(ok=False,exception=type(error).__module__+'.'+type(error).__name__,message=str(error)),ensure_ascii=False),flush=True)
    db.close()

if __name__ == '__main__': serve(sys.argv[1])
