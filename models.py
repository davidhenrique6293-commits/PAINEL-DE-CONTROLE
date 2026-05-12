"""
Módulo de models e acesso ao banco de dados (SQLite).

Este arquivo encapsula a criação de conexão com o DB, inicialização das
tabelas e funções utilitárias para manipular os dados da aplicação.

Comentários importantes em pt-BR foram adicionados para explicar seções
críticas: inicialização do DB, criação de tabelas, triggers e helpers.
"""

import sqlite3 
import re 
from typing import Optional 
from werkzeug .security import generate_password_hash ,check_password_hash 

DB_PATH ='data.db'
ADMIN_DB_PATH ='admin.db'

def get_conn ():
    conn =sqlite3 .connect (DB_PATH )
    conn .row_factory =sqlite3 .Row 
    return conn 

def init_db ():
    conn =get_conn ()
    cur =conn .cursor ()
    cur .execute ('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        name TEXT,
        sala TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        active INTEGER DEFAULT 1
    )
    ''')

    try :
        cur .execute ('''
        CREATE TRIGGER IF NOT EXISTS validate_users_password_hash_insert
        BEFORE INSERT ON users
        FOR EACH ROW
        WHEN NOT (
            NEW.password_hash LIKE 'scrypt:%' OR
            NEW.password_hash LIKE 'pbkdf2:%' OR
            NEW.password_hash LIKE 'sha256:%' OR
            NEW.password_hash LIKE 'bcrypt:%' OR
            NEW.password_hash LIKE 'argon2:%'
        )
        BEGIN
            SELECT RAISE(ABORT, 'invalid password_hash format');
        END;
        ''')
        cur .execute ('''
        CREATE TRIGGER IF NOT EXISTS validate_users_password_hash_update
        BEFORE UPDATE OF password_hash ON users
        FOR EACH ROW
        WHEN NOT (
            NEW.password_hash LIKE 'scrypt:%' OR
            NEW.password_hash LIKE 'pbkdf2:%' OR
            NEW.password_hash LIKE 'sha256:%' OR
            NEW.password_hash LIKE 'bcrypt:%' OR
            NEW.password_hash LIKE 'argon2:%'
        )
        BEGIN
            SELECT RAISE(ABORT, 'invalid password_hash format');
        END;
        ''')
        conn .commit ()
    except Exception :

        pass 
    conn .commit ()
    try :
        cur .execute ("PRAGMA table_info(users)")
        cols =[r ['name']for r in cur .fetchall ()]
        if 'active'not in cols :
            cur .execute ('ALTER TABLE users ADD COLUMN active INTEGER DEFAULT 1')
            conn .commit ()
        if 'avatar_filename'not in cols :
            cur .execute ('ALTER TABLE users ADD COLUMN avatar_filename TEXT')
            conn .commit ()
        if 'avatar_blob'not in cols :
            try :
                cur .execute ('ALTER TABLE users ADD COLUMN avatar_blob BLOB')
                conn .commit ()
            except Exception :
                pass 
        if 'avatar_mime'not in cols :
            try :
                cur .execute ('ALTER TABLE users ADD COLUMN avatar_mime TEXT')
                conn .commit ()
            except Exception :
                pass 
        try :
            cur .execute ('''
            CREATE TABLE IF NOT EXISTS user_avatars (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                avatar_blob BLOB,
                avatar_mime TEXT,
                avatar_filename TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
            ''')
            cur .execute ('CREATE INDEX IF NOT EXISTS idx_user_avatars_user_id ON user_avatars(user_id)')
            conn .commit ()
        except Exception :
            pass 
    except Exception :
        pass 
    try :
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS contents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sala TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT,
            body TEXT,
            author TEXT,
            start_date TEXT,
            due_date TEXT,
            materia TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        conn .commit ()
    except Exception :
        pass 
    try :

        cur .execute ('''
        CREATE TABLE IF NOT EXISTS provas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id INTEGER,
            sala TEXT NOT NULL,
            title TEXT,
            body TEXT,
            author TEXT,
            materia TEXT,
            start_date TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS prova_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prova_id INTEGER NOT NULL,
            qindex INTEGER DEFAULT 0,
            type TEXT,
            enunciado TEXT,
            text TEXT,
            media TEXT,
            points INTEGER DEFAULT 1,
            expected TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS prova_choices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            cindex INTEGER DEFAULT 0,
            text TEXT,
            is_correct INTEGER DEFAULT 0
        )
        ''')
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS prova_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER,
            prova_id INTEGER,
            filename TEXT,
            url TEXT,
            mime TEXT,
            blob BLOB,
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_provas_sala ON provas(sala)')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_prova_questions_prova_id ON prova_questions(prova_id)')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_prova_choices_question_id ON prova_choices(question_id)')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_prova_attachments_question_id ON prova_attachments(question_id)')

        cur .execute ('''
        CREATE TABLE IF NOT EXISTS prova_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            answers TEXT,
            score REAL,
            submitted_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_prova_submissions_content_id ON prova_submissions(content_id)')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_prova_submissions_account_id ON prova_submissions(account_id)')
        conn .commit ()
    except Exception :
        pass 
    try :
        cur .execute ("PRAGMA table_info(contents)")
        cols =[r ['name']for r in cur .fetchall ()]
        if 'author'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN author TEXT')
                conn .commit ()
            except Exception :
                pass 
        if 'start_date'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN start_date TEXT')
                conn .commit ()
            except Exception :
                pass 
        if 'due_date'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN due_date TEXT')
                conn .commit ()
            except Exception :
                pass 
        if 'subkind'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN subkind TEXT')
                conn .commit ()
            except Exception :
                pass 
        if 'materia'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN materia TEXT')
                conn .commit ()
            except Exception :
                pass 
        if 'questions'not in cols :
            try :
                cur .execute ('ALTER TABLE contents ADD COLUMN questions TEXT')
                conn .commit ()
            except Exception :
                pass 
    except Exception :
        pass 
    try :
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sala TEXT NOT NULL,
            data TEXT NOT NULL,
            created_by TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT
        )
        ''')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_schedules_sala ON schedules(sala)')
        conn .commit ()
    except Exception :
        pass 

    try :
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS schedule_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sala TEXT NOT NULL,
            periodo INTEGER NOT NULL,
            dia TEXT NOT NULL,
            horario TEXT,
            disciplina TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT
        )
        ''')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_schedule_slots_sala ON schedule_slots(sala)')
        cur .execute ('CREATE INDEX IF NOT EXISTS idx_schedule_slots_sala_periodo ON schedule_slots(sala, periodo)')
        conn .commit ()
    except Exception :
        pass 
    try :
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS salas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')
        conn .commit ()
    except Exception :
        pass 
    conn .close ()

def get_admin_conn ():
    conn =sqlite3 .connect (ADMIN_DB_PATH )
    conn .row_factory =sqlite3 .Row 
    return conn 


def init_admin_db ():
    """Inicializa o banco de dados de administradores (arquivo separado `admin.db`)."""
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('''
        CREATE TABLE IF NOT EXISTS admin_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT,
            password_hash TEXT NOT NULL,
            active INTEGER DEFAULT 1,
            cargo TEXT DEFAULT 'moderador',
            created_at TEXT DEFAULT (datetime('now'))
        )
        ''')

        try :
            cur .execute ('''
            CREATE TRIGGER IF NOT EXISTS validate_admin_password_hash_insert
            BEFORE INSERT ON admin_accounts
            FOR EACH ROW
            WHEN NOT (
                NEW.password_hash LIKE 'scrypt:%' OR
                NEW.password_hash LIKE 'pbkdf2:%' OR
                NEW.password_hash LIKE 'sha256:%' OR
                NEW.password_hash LIKE 'bcrypt:%' OR
                NEW.password_hash LIKE 'argon2:%'
            )
            BEGIN
                SELECT RAISE(ABORT, 'invalid password_hash format');
            END;
            ''')
            cur .execute ('''
            CREATE TRIGGER IF NOT EXISTS validate_admin_password_hash_update
            BEFORE UPDATE OF password_hash ON admin_accounts
            FOR EACH ROW
            WHEN NOT (
                NEW.password_hash LIKE 'scrypt:%' OR
                NEW.password_hash LIKE 'pbkdf2:%' OR
                NEW.password_hash LIKE 'sha256:%' OR
                NEW.password_hash LIKE 'bcrypt:%' OR
                NEW.password_hash LIKE 'argon2:%'
            )
            BEGIN
                SELECT RAISE(ABORT, 'invalid password_hash format');
            END;
            ''')
            conn .commit ()
        except Exception :
            pass 
        conn .commit ()

        try :
            cur .execute ('PRAGMA table_info(admin_accounts)')
            cols =[r ['name']for r in cur .fetchall ()]
            if 'cargo'not in cols :
                try :
                    cur .execute ("ALTER TABLE admin_accounts ADD COLUMN cargo TEXT DEFAULT 'moderador'")
                    conn .commit ()
                except Exception :
                    pass 
            if 'avatar_filename'not in cols :
                try :
                    cur .execute ('ALTER TABLE admin_accounts ADD COLUMN avatar_filename TEXT')
                    conn .commit ()
                except Exception :
                    pass 
            if 'avatar_blob'not in cols :
                try :
                    cur .execute ('ALTER TABLE admin_accounts ADD COLUMN avatar_blob BLOB')
                    conn .commit ()
                except Exception :
                    pass 
            if 'avatar_mime'not in cols :
                try :
                    cur .execute ('ALTER TABLE admin_accounts ADD COLUMN avatar_mime TEXT')
                    conn .commit ()
                except Exception :
                    pass 
            try :
                cur .execute ('''
                CREATE TABLE IF NOT EXISTS admin_avatars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    admin_id INTEGER NOT NULL,
                    avatar_blob BLOB,
                    avatar_mime TEXT,
                    avatar_filename TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                )
                ''')
                cur .execute ('CREATE INDEX IF NOT EXISTS idx_admin_avatars_admin_id ON admin_avatars(admin_id)')
                conn .commit ()
            except Exception :
                pass 
        except Exception :
            pass 
    finally :
        conn .close ()


try :

    init_admin_db ()
except Exception :

    pass 


def create_schedule (sala :str ,data_json :str ,created_by :Optional [str ]=None ):
    """Armazena a planilha (JSON) para uma `sala` e retorna o id inserido."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('INSERT INTO schedules (sala, data, created_by) VALUES (?, ?, ?)',(sala ,data_json ,created_by ))
        conn .commit ()
        return cur .lastrowid 
    finally :
        conn .close ()


def save_prova_submission (content_id :int ,account_id :int ,answers_json :str ,score :float =None ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id FROM prova_submissions WHERE content_id = ? AND account_id = ? LIMIT 1',(content_id ,account_id ))
        existing =cur .fetchone ()
        if existing :
            cur .execute ('UPDATE prova_submissions SET answers = ?, score = ?, submitted_at = datetime(\'now\') WHERE id = ?',(answers_json ,score ,existing ['id']))
        else :
            cur .execute ('INSERT INTO prova_submissions (content_id, account_id, answers, score) VALUES (?, ?, ?, ?)',(content_id ,account_id ,answers_json ,score ))
        conn .commit ()
        return True 
    finally :
        conn .close ()


def get_prova_submissions_for_sala (sala :str ,content_id :int =None ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        q ='SELECT ps.id, ps.content_id, ps.account_id, ps.answers, ps.score, ps.submitted_at, u.name as account_name, u.email as account_email, u.sala as sala FROM prova_submissions ps JOIN users u ON u.id = ps.account_id WHERE u.sala = ?'
        params =[sala ]
        if content_id :
            q +=' AND ps.content_id = ?'
            params .append (content_id )
        q +=' ORDER BY ps.submitted_at DESC'
        cur .execute (q ,params )
        rows =cur .fetchall ()
        return rows 
    finally :
        conn .close ()


def get_prova_submission (content_id :int ,account_id :int ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id, content_id, account_id, answers, score, submitted_at FROM prova_submissions WHERE content_id = ? AND account_id = ? LIMIT 1',(content_id ,account_id ))
        return cur .fetchone ()
    finally :
        conn .close ()


def get_schedule (sala :str ):
    """Retorna o registro mais recente de schedule para a `sala` ou None."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id, sala, data, created_by, created_at, updated_at FROM schedules WHERE sala = ? ORDER BY created_at DESC LIMIT 1',(sala ,))
        row =cur .fetchone ()
        return row 
    finally :
        conn .close ()


def create_or_update_schedule_slot (sala :str ,periodo :int ,dia :str ,horario :str =None ,disciplina :str =None ):
    """Cria ou atualiza um slot de horário. Retorna o id do registro."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id FROM schedule_slots WHERE sala = ? AND periodo = ? AND dia = ?',(sala ,periodo ,dia ))
        existing =cur .fetchone ()

        if existing :
            cur .execute ('''UPDATE schedule_slots 
                          SET horario = ?, disciplina = ?, updated_at = datetime('now')
                          WHERE sala = ? AND periodo = ? AND dia = ?''',
            (horario ,disciplina ,sala ,periodo ,dia ))
            conn .commit ()
            return existing ['id']
        else :
            cur .execute ('''INSERT INTO schedule_slots (sala, periodo, dia, horario, disciplina)
                          VALUES (?, ?, ?, ?, ?)''',
            (sala ,periodo ,dia ,horario ,disciplina ))
            conn .commit ()
            return cur .lastrowid 
    finally :
        conn .close ()


def get_schedule_slots (sala :str ):
    """Retorna todos os slots de uma sala, organizados por período e dia."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('''SELECT id, sala, periodo, dia, horario, disciplina, created_at, updated_at
                      FROM schedule_slots
                      WHERE sala = ?
                      ORDER BY periodo ASC, 
                               CASE dia 
                                   WHEN 'segunda' THEN 1 
                                   WHEN 'terca' THEN 2 
                                   WHEN 'quarta' THEN 3 
                                   WHEN 'quinta' THEN 4 
                                   WHEN 'sexta' THEN 5 
                               END ASC''',(sala ,))
        rows =cur .fetchall ()
        return [dict (row )for row in rows ]
    finally :
        conn .close ()


def delete_schedule_slots_sala (sala :str ):
    """Deleta todos os slots de uma sala."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('DELETE FROM schedule_slots WHERE sala = ?',(sala ,))
        conn .commit ()
        return cur .rowcount 
    finally :
        conn .close ()


def bulk_insert_schedule_slots (sala :str ,slots_data :list ):
    """Insere múltiplos slots de horário. 
    slots_data: lista de dicts com keys {periodo, dia, horario, disciplina}
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('DELETE FROM schedule_slots WHERE sala = ?',(sala ,))

        for slot in slots_data :
            cur .execute ('''INSERT INTO schedule_slots (sala, periodo, dia, horario, disciplina)
                          VALUES (?, ?, ?, ?, ?)''',
            (sala ,slot .get ('periodo'),slot .get ('dia'),slot .get ('horario'),slot .get ('disciplina')))
        conn .commit ()
        return len (slots_data )
    finally :
        conn .close ()

def create_user (email :str ,name :str ,sala :str ,password :str ):
    """Cria usuário. O banco armazena o identificador em `email`.
    Parâmetro se chama `email` no código da aplicação.
    """

    def _is_printable_ascii (value ):
        try :
            return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
        except Exception :
            return False 

    if not _is_printable_ascii (email ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')
    if name and not _is_printable_ascii (name ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')
    if sala and not _is_printable_ascii (sala ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')

    conn =get_conn ()
    cur =conn .cursor ()
    ph =generate_password_hash (password )
    try :
        cur .execute ('INSERT INTO users (email, name, sala, password_hash) VALUES (?, ?, ?, ?)',
        (email ,name ,sala or '',ph ))
        conn .commit ()
        return cur .lastrowid 
    finally :
        conn .close ()


def create_admin (email :str ,name :str ,password :str ,cargo :str ='moderador'):
    """Cria uma conta administrativa no DB `admin.db` e retorna o id inserido."""

    def _is_printable_ascii (value ):
        try :
            return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
        except Exception :
            return False 

    if not _is_printable_ascii (email ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')
    if name and not _is_printable_ascii (name ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')
    if cargo and not _is_printable_ascii (cargo ):
        raise ValueError ('Caracteres não permitidos estão sendo utilizados')

    conn =get_admin_conn ()
    cur =conn .cursor ()
    ph =generate_password_hash (password )
    try :
        cur .execute ('INSERT INTO admin_accounts (email, name, password_hash, cargo) VALUES (?, ?, ?, ?)',
        (email ,name ,ph ,cargo or 'moderador'))
        conn .commit ()
        return cur .lastrowid 
    finally :
        conn .close ()


def _get_admin_by_email (email :str )->Optional [sqlite3 .Row ]:
    conn =get_admin_conn ()
    cur =conn .cursor ()
    cur .execute ('SELECT * FROM admin_accounts WHERE email = ?',(email ,))
    row =cur .fetchone ()
    conn .close ()
    return row 


def get_admin_by_email (email :str )->Optional [sqlite3 .Row ]:
    return _get_admin_by_email (email )


def get_admin_by_id (admin_id :int )->Optional [sqlite3 .Row ]:
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT * FROM admin_accounts WHERE id = ?',(admin_id ,))
        row =cur .fetchone ()
        return row 
    finally :
        conn .close ()


def _verify_admin_by_email (email :str ,password :str )->Optional [sqlite3 .Row ]:
    admin =_get_admin_by_email (email )
    if not admin :
        return None 
    try :
        active =admin ['active']if 'active'in admin .keys ()else 1 
    except Exception :
        active =1 
    if active ==0 :
        return None 
    if check_password_hash (admin ['password_hash'],password ):
        return admin 
    return None 


def verify_admin_email (email :str ,password :str )->Optional [sqlite3 .Row ]:
    return _verify_admin_by_email (email ,password )


def update_admin_password (admin_id :int ,password_hash :str ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE admin_accounts SET password_hash = ? WHERE id = ?',(password_hash ,admin_id ))
        conn .commit ()
    finally :
        conn .close ()


def update_admin_name (admin_id :int ,name :str ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE admin_accounts SET name = ? WHERE id = ?',(name or '',admin_id ))
        conn .commit ()
    finally :
        conn .close ()


def set_admin_avatar_blob (admin_id :int ,blob :bytes ,mime :str ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :

        cur .execute ('UPDATE admin_accounts SET avatar_filename = ? WHERE id = ?',(None ,admin_id ))
        conn .commit ()
        cur .execute ('INSERT INTO admin_avatars (admin_id, avatar_blob, avatar_mime) VALUES (?, ?, ?)',
        (admin_id ,blob ,mime or ''))
        conn .commit ()
        try :
            cur .execute ('''
                DELETE FROM admin_avatars
                WHERE admin_id = ? AND id NOT IN (
                    SELECT id FROM (
                        SELECT id FROM admin_avatars WHERE admin_id = ? ORDER BY created_at DESC, id DESC LIMIT 5
                    )
                )
            ''',(admin_id ,admin_id ))
            conn .commit ()
        except Exception :
            pass 
    finally :
        conn .close ()


def get_admin_avatar_blob (admin_id :int ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        try :
            cur .execute ('SELECT avatar_blob, avatar_mime FROM admin_avatars WHERE admin_id = ? AND avatar_blob IS NOT NULL ORDER BY created_at DESC, id DESC LIMIT 1',(admin_id ,))
            r =cur .fetchone ()
            if r :
                try :
                    return (r ['avatar_blob'],r ['avatar_mime'])
                except Exception :
                    return (r [0 ],r [1 ])
        except Exception :
            pass 
        cur .execute ('SELECT avatar_blob, avatar_mime FROM admin_accounts WHERE id = ?',(admin_id ,))
        row =cur .fetchone ()
        if not row :
            return (None ,None )
        try :
            return (row ['avatar_blob'],row ['avatar_mime'])
        except Exception :
            return (row [0 ],row [1 ])
    finally :
        conn .close ()


def set_admin_avatar_filename (admin_id :int ,filename :str ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE admin_accounts SET avatar_filename = ? WHERE id = ?',(filename ,admin_id ))
        conn .commit ()
        try :
            cur .execute ('INSERT INTO admin_avatars (admin_id, avatar_filename) VALUES (?, ?)',(admin_id ,filename ))
            conn .commit ()
            cur .execute ('''
                DELETE FROM admin_avatars
                WHERE admin_id = ? AND id NOT IN (
                    SELECT id FROM (
                        SELECT id FROM admin_avatars WHERE admin_id = ? ORDER BY created_at DESC, id DESC LIMIT 5
                    )
                )
            ''',(admin_id ,admin_id ))
            conn .commit ()
        except Exception :
            pass 
    finally :
        conn .close ()


def list_admins_summary ():
    """Retorna lista de dicionários com id, email e avatar_filename para todos os admins."""
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id, email, cargo, avatar_filename FROM admin_accounts')
        rows =cur .fetchall ()
        out =[]
        for r in rows :
            try :
                aid =r ['id']
                email =r ['email']if 'email'in r .keys ()else (r [1 ]if len (r )>1 else '')
                cargo =r ['cargo']if 'cargo'in r .keys ()else (r [2 ]if len (r )>2 else None )
                avatar =r ['avatar_filename']if 'avatar_filename'in r .keys ()else (r [3 ]if len (r )>3 else None )
            except Exception :
                try :
                    aid =r [0 ]
                except Exception :
                    aid =None 
                try :
                    email =r [1 ]
                except Exception :
                    email =''
                try :
                    cargo =r [2 ]
                except Exception :
                    cargo =None 
                try :
                    avatar =r [3 ]
                except Exception :
                    avatar =None 
            out .append ({'id':aid ,'email':email ,'cargo':cargo ,'avatar_filename':avatar })
        return out 
    finally :
        conn .close ()


def get_admin_avatar_filename (admin_id :int ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT avatar_filename FROM admin_accounts WHERE id = ?',(admin_id ,))
        r =cur .fetchone ()
        if not r :
            return None 
        try :
            return r ['avatar_filename']
        except Exception :
            return r [0 ]
    finally :
        conn .close ()


def list_salas ():
    """Retorna lista de nomes de salas cadastradas no DB (ordem alfabética)."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        try :
            cur .execute ('SELECT name FROM salas ORDER BY name COLLATE NOCASE ASC')
            rows =cur .fetchall ()
            return [r ['name']if 'name'in r .keys ()else r [0 ]for r in rows ]
        except Exception :
            return []
    finally :
        conn .close ()


def add_sala (name :str ):
    """Adiciona uma nova sala ao DB. Retorna id inserido ou None se falhar."""
    if not name :
        return None 
    name =str (name ).strip ()
    if not name :
        return None 
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('INSERT OR IGNORE INTO salas (name) VALUES (?)',(name ,))
        conn .commit ()

        cur .execute ('SELECT id FROM salas WHERE name = ?',(name ,))
        r =cur .fetchone ()
        if not r :
            return None 
        try :
            return r ['id']
        except Exception :
            return r [0 ]
    finally :
        conn .close ()


def delete_sala (name :str ):
    """Tenta deletar a sala do DB.
    Retorna (True, '') em sucesso ou (False, motivo) se houver referências ou erro.
    """
    if not name :
        return (False ,'nome inválido')
    name =str (name ).strip ()
    conn =get_conn ()
    cur =conn .cursor ()
    try :

        cur .execute ('SELECT COUNT(1) FROM users WHERE sala = ?',(name ,))
        u =cur .fetchone ()[0 ]
        if u and int (u )>0 :
            return (False ,'existem usuários associados a esta sala')
        cur .execute ('SELECT COUNT(1) FROM contents WHERE sala = ?',(name ,))
        c =cur .fetchone ()[0 ]
        if c and int (c )>0 :
            return (False ,'existem conteúdos associados a esta sala')

        try :
            cur .execute ("SELECT COUNT(1) FROM schedules WHERE sala = ? AND data NOT LIKE '%\"lunch\"%'",(name ,))
            s =cur .fetchone ()[0 ]
        except Exception :

            cur .execute ('SELECT COUNT(1) FROM schedules WHERE sala = ?',(name ,))
            s =cur .fetchone ()[0 ]
        if s and int (s )>0 :
            return (False ,'existem agendas associadas a esta sala')
        cur .execute ('SELECT COUNT(1) FROM schedule_slots WHERE sala = ?',(name ,))
        ss =cur .fetchone ()[0 ]
        if ss and int (ss )>0 :
            return (False ,'existem slots de horário associados a esta sala')

        cur .execute ('DELETE FROM salas WHERE name = ?',(name ,))
        conn .commit ()
        return (True ,'')
    except Exception as e :
        return (False ,str (e ))
    finally :
        conn .close ()


def delete_users_by_sala (sala :str ):
    """Deleta todas as contas associadas à `sala`.
    Retorna o número de contas deletadas.
    """
    if not sala :
        return 0 
    conn =get_conn ()
    cur =conn .cursor ()
    try :

        try :
            cur .execute ('SELECT id FROM users WHERE sala = ?',(sala ,))
            rows =cur .fetchall ()
            ids =[]
            for r in rows :
                try :
                    ids .append (r ['id'])
                except Exception :
                    ids .append (r [0 ])
        except Exception :
            ids =[]

        for uid in ids :
            try :
                cur .execute ('DELETE FROM prova_submissions WHERE account_id = ?',(uid ,))
            except Exception :
                pass 
            try :
                cur .execute ('DELETE FROM user_avatars WHERE user_id = ?',(uid ,))
            except Exception :
                pass 

        cur .execute ('DELETE FROM users WHERE sala = ?',(sala ,))
        deleted =cur .rowcount 
        conn .commit ()
        return deleted 
    except Exception :
        conn .rollback ()
        return 0 
    finally :
        conn .close ()


def set_admin_active (admin_id :int ,active :int ):
    conn =get_admin_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE admin_accounts SET active = ? WHERE id = ?',(1 if active else 0 ,admin_id ))
        conn .commit ()
    finally :
        conn .close ()


def update_user_sala (user_id :int ,sala :str ):
    """Atualiza a sala do usuário (útil no primeiro login)."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET sala = ? WHERE id = ?',(sala or '',user_id ))
        conn .commit ()
    finally :
        conn .close ()

def _get_user_by_email (email :str )->Optional [sqlite3 .Row ]:
    """Internal: busca usuário pelo campo `email` no DB."""
    conn =get_conn ()
    cur =conn .cursor ()
    cur .execute ('SELECT * FROM users WHERE email = ?',(email ,))
    row =cur .fetchone ()
    conn .close ()
    return row 


def get_user_by_email (email :str )->Optional [sqlite3 .Row ]:
    """Alias público para buscar usuário pelo email."""
    return _get_user_by_email (email )

def get_user_by_id (user_id :int )->Optional [sqlite3 .Row ]:
    conn =get_conn ()
    cur =conn .cursor ()
    cur .execute ('SELECT * FROM users WHERE id = ?',(user_id ,))
    row =cur .fetchone ()
    conn .close ()
    return row 

def _verify_user_by_email (email :str ,password :str )->Optional [sqlite3 .Row ]:
    """Internal: verifica usuário (por `email`) e senha. Use `verify_user_email` publicamente."""
    user =_get_user_by_email (email )
    if not user :
        return None 
    try :
        active =user ['active']if 'active'in user .keys ()else 1 
    except Exception :
        active =1 
    if active ==0 :
        return None 
    if check_password_hash (user ['password_hash'],password ):
        return user 
    return None 


def verify_user_email (email :str ,password :str )->Optional [sqlite3 .Row ]:
    """Alias público que verifica credenciais por email."""
    return _verify_user_by_email (email ,password )


def create_content (sala :str ,kind :str ,title :str ,body :str ,author :str =None ,start_date :str =None ,due_date :str =None ,subkind :str =None ,materia :str =None ,questions :str =None )->int :
    """Insere um item de conteúdo para uma sala e tipo (kind). Retorna o id.

    Campos adicionais opcionais: author, start_date, due_date, subkind.
    Mantemos compatibilidade com chamadas antigas passando apenas os quatro primeiros parâmetros.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('INSERT INTO contents (sala, kind, title, body, author, start_date, due_date, subkind, materia, questions) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (sala ,kind ,title ,body ,author or None ,start_date or None ,due_date or None ,subkind or None ,materia or None ,questions or None ))
        conn .commit ()
        return cur .lastrowid 
    finally :
        conn .close ()


def get_contents_for_sala (sala :str ,kind :Optional [str ]=None ):
    """Retorna lista de sqlite3.Row para uma sala. Se `kind` informado, filtra por kind."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        if kind :
            cur .execute ('SELECT * FROM contents WHERE sala = ? AND kind = ? ORDER BY created_at DESC',(sala ,kind ))
        else :
            cur .execute ('SELECT * FROM contents WHERE sala = ? ORDER BY created_at DESC',(sala ,))
        rows =cur .fetchall ()
        return rows 
    finally :
        conn .close ()


def get_contents (kind :Optional [str ]=None ):
    """Retorna todos os conteúdos do sistema. Se `kind` for informado, filtra por tipo.
    Útil para administradores que querem ver conteúdos de todas as salas.
    Retorna lista de sqlite3.Row ordenada por created_at desc.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        if kind :
            cur .execute ('SELECT * FROM contents WHERE kind = ? ORDER BY created_at DESC',(kind ,))
        else :
            cur .execute ('SELECT * FROM contents ORDER BY created_at DESC')
        rows =cur .fetchall ()
        return rows 
    finally :
        conn .close ()


def delete_content (content_id :int ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :

        try :
            cur .execute ('DELETE FROM prova_submissions WHERE content_id = ?',(content_id ,))
        except Exception :
            pass 


        try :
            cur .execute ('SELECT id FROM provas WHERE content_id = ?',(content_id ,))
            rows =cur .fetchall ()
            prova_ids =[r ['id']for r in rows ]if rows else []
            if prova_ids :

                placeholders =','.join (['?']*len (prova_ids ))
                cur .execute (f'DELETE FROM prova_attachments WHERE prova_id IN ({placeholders })',prova_ids )

                cur .execute (f'DELETE FROM prova_choices WHERE question_id IN (SELECT id FROM prova_questions WHERE prova_id IN ({placeholders }))',prova_ids )

                cur .execute (f'DELETE FROM prova_questions WHERE prova_id IN ({placeholders })',prova_ids )

                cur .execute (f'DELETE FROM provas WHERE id IN ({placeholders })',prova_ids )
        except Exception :
            pass 


        cur .execute ('DELETE FROM contents WHERE id = ?',(content_id ,))
        conn .commit ()
    finally :
        conn .close ()


def get_content_by_id (content_id :int ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT * FROM contents WHERE id = ?',(content_id ,))
        return cur .fetchone ()
    finally :
        conn .close ()


def update_content_fields (content_id :int ,title :str =None ,body :str =None ,author :str =None ,start_date :str =None ,due_date :str =None ,materia :str =None ):
    """Atualiza apenas os campos editáveis de um conteúdo."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        updates =[]
        params =[]

        if title is not None :
            updates .append ('title = ?')
            params .append (title )
        if body is not None :
            updates .append ('body = ?')
            params .append (body )
        if author is not None :
            updates .append ('author = ?')
            params .append (author )
        if start_date is not None :
            updates .append ('start_date = ?')
            params .append (start_date )
        if due_date is not None :
            updates .append ('due_date = ?')
            params .append (due_date )
        if materia is not None :
            updates .append ('materia = ?')
            params .append (materia )

        if not updates :
            return 

        params .append (content_id )
        query ='UPDATE contents SET '+', '.join (updates )+' WHERE id = ?'
        cur .execute (query ,params )
        conn .commit ()
    finally :
        conn .close ()


def update_content_questions (content_id :int ,questions_json :str ):
    """Atualiza o campo `questions` de um conteúdo (armazenado como JSON string)."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE contents SET questions = ? WHERE id = ?',(questions_json ,content_id ))
        conn .commit ()
    finally :
        conn .close ()


def create_prova (sala :str ,title :str ,body :str ,author :str =None ,start_date :str =None ,materia :str =None ,questions_json :str =None ,content_id :int =None )->int :
    """Cria um registro em `provas` e insere suas questões, escolhas e anexos.

    - `questions_json` deve ser uma string JSON representando lista de questões.
    - Cada questão pode conter: type, enunciado, text, media (HTML), points, expected, choices (array), correct (index)
    """
    import json ,re 
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('INSERT INTO provas (content_id, sala, title, body, author, materia, start_date) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (content_id ,sala ,title ,body ,author or None ,materia or None ,start_date or None ))
        prova_id =cur .lastrowid 

        parsed =[]
        if questions_json :
            try :
                parsed =json .loads (questions_json )
            except Exception :
                parsed =[]
        for idx ,q in enumerate (parsed or []):
            try :
                qtype =q .get ('type')if isinstance (q ,dict )else None 
                enun =(q .get ('enunciado')if isinstance (q ,dict )else None )or None 
                text =(q .get ('text')if isinstance (q ,dict )else None )or None 
                media =(q .get ('media')if isinstance (q ,dict )else None )or None 
                points =int (q .get ('points'))if (isinstance (q ,dict )and q .get ('points')is not None )else 1 
                expected =(q .get ('expected')if isinstance (q ,dict )else None )or None 
                cur .execute ('INSERT INTO prova_questions (prova_id, qindex, type, enunciado, text, media, points, expected) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (prova_id ,idx ,qtype ,enun ,text ,media ,points ,expected ))
                question_id =cur .lastrowid 

                if isinstance (q ,dict )and q .get ('choices')and isinstance (q .get ('choices'),(list ,tuple )):
                    for cidx ,ctext in enumerate (q .get ('choices')or []):
                        is_correct =1 if (('correct'in q and q .get ('correct')==cidx )or (q .get ('correct')==cidx ))else 0 
                        cur .execute ('INSERT INTO prova_choices (question_id, cindex, text, is_correct) VALUES (?, ?, ?, ?)',
                        (question_id ,cidx ,ctext ,is_correct ))

                if media and isinstance (media ,str ):
                    try :

                        for m in re .finditer (r'<img[^>]+src=["\']?([^"\'> ]+)["\']?',media ,re .IGNORECASE ):
                            src =m .group (1 )
                            filename =src .split ('/')[-1 ]if '/'in src else src 

                            try :
                                aid_match =None 
                                try :
                                    import urllib .parse as _up 
                                    up =_up .urlparse (src )
                                    path =up .path or src 
                                    import re as _re 
                                    mm =_re .search (r'/api/attachment/(\d+)',path )
                                    if mm :
                                        aid_match =int (mm .group (1 ))
                                except Exception :
                                    aid_match =None 
                                if aid_match :

                                    cur .execute ('SELECT id FROM prova_attachments WHERE id = ?',(aid_match ,))
                                    ex =cur .fetchone ()
                                    if ex :
                                        try :
                                            cur .execute ('UPDATE prova_attachments SET question_id = ?, prova_id = ? WHERE id = ?',(question_id ,prova_id ,aid_match ))
                                        except Exception :
                                            pass 
                                        continue 
                            except Exception :
                                pass 

                            cur .execute ('INSERT INTO prova_attachments (question_id, prova_id, filename, url) VALUES (?, ?, ?, ?)',
                            (question_id ,prova_id ,filename ,src ))
                    except Exception :
                        pass 
            except Exception :

                pass 
        conn .commit ()
        return prova_id 
    finally :
        conn .close ()


def create_prova_attachment_blob (filename :str ,blob :bytes ,mime :str =None ,question_id :int =None ,prova_id :int =None )->int :
    """Insere um anexo binário em `prova_attachments` e retorna o id inserido."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('INSERT INTO prova_attachments (question_id, prova_id, filename, url, mime, blob) VALUES (?, ?, ?, ?, ?, ?)',
        (question_id ,prova_id ,filename ,None ,mime or '',blob ))
        conn .commit ()
        return cur .lastrowid 
    finally :
        conn .close ()


def get_prova_attachment_by_id (aid :int ):
    """Retorna o registro de `prova_attachments` como dict ou None."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT * FROM prova_attachments WHERE id = ?',(aid ,))
        row =cur .fetchone ()
        if not row :
            return None 
        return dict (row )
    finally :
        conn .close ()


def update_content (content_id :int ,sala :str ,kind :str ,title :str ,body :str ,author :str =None ,start_date :str =None ,due_date :str =None ,subkind :str =None ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE contents SET sala = ?, kind = ?, title = ?, body = ?, author = ?, start_date = ?, due_date = ?, subkind = ? WHERE id = ?',
        (sala ,kind ,title ,body ,author or None ,start_date or None ,due_date or None ,subkind or None ,content_id ))
        conn .commit ()
    finally :
        conn .close ()


def update_user_name (user_id :int ,name :str ):
    """Atualiza o nome exibido do usuário."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET name = ? WHERE id = ?',(name or '',user_id ))
        conn .commit ()
    finally :
        conn .close ()


def update_user_password (user_id :int ,password_hash :str ):
    """Atualiza o hash de senha do usuário."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET password_hash = ? WHERE id = ?',(password_hash ,user_id ))
        conn .commit ()
    finally :
        conn .close ()


def set_user_avatar_filename (user_id :int ,filename :str ):
    """Armazena o nome do arquivo de avatar associado ao usuário."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET avatar_filename = ? WHERE id = ?',(filename ,user_id ))
        conn .commit ()
        try :
            cur .execute ('INSERT INTO user_avatars (user_id, avatar_filename) VALUES (?, ?)',(user_id ,filename ))
            conn .commit ()
            cur .execute ('''
                DELETE FROM user_avatars
                WHERE user_id = ? AND id NOT IN (
                    SELECT id FROM (
                        SELECT id FROM user_avatars WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 5
                    )
                )
            ''',(user_id ,user_id ))
            conn .commit ()
        except Exception :
            pass 
    finally :
        conn .close ()


def set_user_active (user_id :int ,active :int ):
    """Define o campo `active` do usuário (1=ativo, 0=inativo).
    Útil para marcar contas especiais (por exemplo admin) como não logáveis via login padrão.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET active = ? WHERE id = ?',(1 if active else 0 ,user_id ))
        conn .commit ()
    finally :
        conn .close ()


def set_user_avatar_blob (user_id :int ,blob :bytes ,mime :str ):
    """Armazena o conteúdo binário do avatar (BLOB) e o MIME-type no DB.

    Também limpa o campo `avatar_filename` para indicar que não há arquivo estático.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('UPDATE users SET avatar_filename = ? WHERE id = ?',(None ,user_id ))
        conn .commit ()
        cur .execute ('INSERT INTO user_avatars (user_id, avatar_blob, avatar_mime) VALUES (?, ?, ?)',
        (user_id ,blob ,mime or ''))
        conn .commit ()
        try :
            cur .execute ('''
                DELETE FROM user_avatars
                WHERE user_id = ? AND id NOT IN (
                    SELECT id FROM (
                        SELECT id FROM user_avatars WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 5
                    )
                )
            ''',(user_id ,user_id ))
            conn .commit ()
        except Exception :
            pass 
    finally :
        conn .close ()


def get_user_avatar_blob (user_id :int ):
    """Retorna tupla (blob, mime) ou (None, None) se não houver.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        try :
            cur .execute ('SELECT avatar_blob, avatar_mime FROM user_avatars WHERE user_id = ? AND avatar_blob IS NOT NULL ORDER BY created_at DESC, id DESC LIMIT 1',(user_id ,))
            r =cur .fetchone ()
            if r :
                try :
                    return (r ['avatar_blob'],r ['avatar_mime'])
                except Exception :
                    return (r [0 ],r [1 ])
        except Exception :
            pass 
        cur .execute ('SELECT avatar_blob, avatar_mime FROM users WHERE id = ?',(user_id ,))
        row =cur .fetchone ()
        if not row :
            return (None ,None )
        try :
            return (row ['avatar_blob'],row ['avatar_mime'])
        except Exception :
            return (row [0 ],row [1 ])
    finally :
        conn .close ()


def get_user_avatar_filename (user_id :int ):
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT avatar_filename FROM users WHERE id = ?',(user_id ,))
        row =cur .fetchone ()
        if not row :
            return None 
        try :
            return row ['avatar_filename']
        except Exception :
            return row [0 ]
    finally :
        conn .close ()


def get_all_avatar_filenames ():
    """Retorna uma lista (pode conter None) com todos os avatar_filename presentes na tabela users."""
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        out =[]
        try :
            cur .execute ('SELECT avatar_filename FROM users WHERE avatar_filename IS NOT NULL AND avatar_filename != ""')
            rows =cur .fetchall ()
            for r in rows :
                try :
                    fn =r ['avatar_filename']
                except Exception :
                    fn =r [0 ]
                if fn :
                    out .append (fn )
        except Exception :
            pass 
        try :
            cur .execute ('SELECT avatar_filename FROM user_avatars WHERE avatar_filename IS NOT NULL AND avatar_filename != ""')
            rows2 =cur .fetchall ()
            for r in rows2 :
                try :
                    fn =r ['avatar_filename']
                except Exception :
                    fn =r [0 ]
                if fn :
                    out .append (fn )
        except Exception :
            pass 
        seen =set ();res =[]
        for f in out :
            if f in seen :continue 
            seen .add (f );res .append (f )
        return res 
    finally :
        conn .close ()


def list_users_summary ():
    """Retorna lista de dicionários com id, email e avatar_filename para todos os usuários.
    Útil para rotas administrativas de diagnóstico.
    """
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id, email, avatar_filename FROM users')
        rows =cur .fetchall ()
        out =[]
        for r in rows :
            try :
                aid =r ['id']
                email =r ['email']if 'email'in r .keys ()else (r [1 ]if len (r )>1 else '')
                avatar =r ['avatar_filename']if 'avatar_filename'in r .keys ()else (r [2 ]if len (r )>2 else None )
            except Exception :
                try :
                    aid =r [0 ]
                except Exception :
                    aid =None 
                try :
                    email =r [1 ]
                except Exception :
                    email =''
                try :
                    avatar =r [2 ]
                except Exception :
                    avatar =None 
            out .append ({'id':aid ,'email':email ,'avatar_filename':avatar })
        return out 
    finally :
        conn .close ()


def list_users_by_sala (sala :str ):
    """Retorna lista de dicionários com `id`, `email`, `name` e `active` para usuários da sala informada."""
    if sala is None :
        return []
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        cur .execute ('SELECT id, email, name, active FROM users WHERE sala = ? ORDER BY email COLLATE NOCASE ASC',(sala ,))
        rows =cur .fetchall ()
        out =[]
        for r in rows :
            try :
                uid =r ['id']
                email =r ['email']if 'email'in r .keys ()else (r [1 ]if len (r )>1 else '')
                name =r ['name']if 'name'in r .keys ()else (r [2 ]if len (r )>2 else '')
                active =r ['active']if 'active'in r .keys ()else (r [3 ]if len (r )>3 else 1 )
            except Exception :
                try :
                    uid =r [0 ]
                except Exception :
                    uid =None 
                try :
                    email =r [1 ]
                except Exception :
                    email =''
                try :
                    name =r [2 ]
                except Exception :
                    name =''
                try :
                    active =r [3 ]
                except Exception :
                    active =1 
            out .append ({'id':uid ,'email':email ,'name':name ,'active':int (active )if active is not None else 1 })
        return out 
    finally :
        conn .close ()


def delete_user (user_id :int ):
    """Tenta deletar o usuário pelo `id`.
    Retorna (True, '') em sucesso ou (False, motivo) em caso de erro.
    Também remove submissões e avatares associados quando aplicável.
    """
    if user_id is None :
        return (False ,'id inválido')
    try :
        uid =int (user_id )
    except Exception :
        return (False ,'id inválido')
    conn =get_conn ()
    cur =conn .cursor ()
    try :

        try :
            cur .execute ('DELETE FROM prova_submissions WHERE account_id = ?',(uid ,))
        except Exception :
            pass 
        try :
            cur .execute ('DELETE FROM user_avatars WHERE user_id = ?',(uid ,))
        except Exception :
            pass 

        cur .execute ('DELETE FROM users WHERE id = ?',(uid ,))
        if cur .rowcount ==0 :
            conn .commit ()
            return (False ,'usuário não encontrado')
        conn .commit ()
        return (True ,'')
    except Exception as e :
        conn .rollback ()
        return (False ,str (e ))
    finally :
        conn .close ()


def get_subjects_for_sala (sala :str ,kind :Optional [str ]='atividades'):
    """Heurística simples para extrair possíveis matérias a partir de titles/bodies dos conteúdos.
    Retorna lista de strings ordenadas por frequência (máx 30).
    """
    import re 
    conn =get_conn ()
    cur =conn .cursor ()
    try :
        if kind :
            cur .execute ('SELECT title, body FROM contents WHERE sala = ? AND kind = ?',(sala ,kind ))
        else :
            cur .execute ('SELECT title, body FROM contents WHERE sala = ?',(sala ,))
        rows =cur .fetchall ()
    finally :
        conn .close ()

    texts =[]
    for r in rows :
        try :
            if r ['title']:texts .append (r ['title'])
        except Exception :
            pass 
        try :
            if r ['body']:texts .append (r ['body'])
        except Exception :
            pass 

    if not texts :
        return []

    combined =' '.join (texts )
    tokens =re .findall (r"[A-Za-zÀ-ÖØ-öø-ÿ]{3,40}",combined )
    freq ={}
    display ={}
    for t in tokens :
        tl =t .strip ()
        if len (tl )<3 :continue 
        key =tl .lower ()
        freq [key ]=freq .get (key ,0 )+1 
        if key not in display :
            display [key ]=tl 

    items =sorted (freq .items (),key =lambda x :x [1 ],reverse =True )
    subjects =[display [k ]for k ,_ in items [:30 ]]
    seen =set ();out =[]
    for s in subjects :
        k =s .lower ()
        if k in seen :continue 
        seen .add (k );out .append (s )
    return out 

