import os 
import logging 
import csv 
import io 
import random 
import string 
from flask import Flask ,render_template ,request ,redirect ,url_for ,session ,abort ,send_file ,flash ,jsonify 
try :
    from dotenv import load_dotenv 
except Exception :
    def load_dotenv ():
        return None 
from functools import wraps 
import models 
import content_handlers 
import time 
import threading 
from werkzeug .utils import secure_filename 
from werkzeug .security import check_password_hash ,generate_password_hash 
import sqlite3 
from types import SimpleNamespace 
import re 

_env_path =os .path .join (os .path .dirname (__file__ ),'.env')
try :

    load_dotenv (_env_path ,override =True )
except TypeError :

    load_dotenv (_env_path )
from datetime import datetime 

app =Flask (__name__ )
app .secret_key =os .getenv ('SECRET_KEY','troque_essa_chave_para_producao')


def fmt_date (value ):
    if not value :
        return ''
    s =str (value ).strip ()

    try :

        if s and re .match (r'^\d{4}-\d{2}-\d{2}',s ):

            try :
                dt =datetime .fromisoformat (s )
            except Exception :
                try :
                    dt =datetime .strptime (s ,'%Y-%m-%d %H:%M:%S')
                except Exception :
                    try :
                        dt =datetime .strptime (s ,'%Y-%m-%d')
                    except Exception :
                        return s 
            if dt .hour ==0 and dt .minute ==0 and dt .second ==0 :
                return dt .strftime ('%d/%m/%Y')
            return dt .strftime ('%d/%m/%Y %H:%M')


        m =re .match (r'^(\d{4})(\d{2})(\d{2})(?:[_T]?(\d{2})(\d{2})(\d{2}))?$',s )
        if m :
            y ,mo ,d =m .group (1 ),m .group (2 ),m .group (3 )
            hh =m .group (4 )or '00'
            mi =m .group (5 )or '00'
            ss =m .group (6 )
            if m .group (4 ):
                return f"{d }/{mo }/{y } {hh }:{mi }"
            return f"{d }/{mo }/{y }"
    except Exception :
        pass 
    return s 



app .jinja_env .filters ['fmt_date']=fmt_date 

"""
Arquivo principal de aplicação Flask: define o app, carregamento de
configurações, utilitários e endpoints. Seções importantes abaixo têm
comentários em pt-BR explicando seu propósito (autenticação, upload,
endpoints de provas, APIs auxiliares, etc.).
"""





def _load_admin_keys_from_env ():
    base =os .getenv ('ADMIN_KEY','')
    prof =os .getenv ('ADMIN_KEY_PROFESSOR')
    coord =os .getenv ('ADMIN_KEY_COORDENACAO')
    mod =os .getenv ('ADMIN_KEY_MODERADOR')

    prof =prof .strip ()if isinstance (prof ,str )and prof .strip ()else None 
    coord =coord .strip ()if isinstance (coord ,str )and coord .strip ()else None 
    mod =mod .strip ()if isinstance (mod ,str )and mod .strip ()else None 
    base =base .strip ()if isinstance (base ,str )and base .strip ()else None 

    if not prof and base :
        prof =base 
    if not coord and base :
        coord =base 
    if not mod and base :
        mod =base 
    return {
    'professor':prof or '',
    'coordenacao':coord or '',
    'moderador':mod or ''
    }

app .config ['ADMIN_KEYS']=_load_admin_keys_from_env ()
try :
    import json 
    import traceback 
    with open (os .path .join (os .path .dirname (__file__ ),'salas.json'),'r',encoding ='utf-8')as f :
        app .config ['ALLOWED_SALAS']=json .load (f )
except Exception :
    app .config ['ALLOWED_SALAS']=[
    '1°A','1°B','1°C','1°D','1°E','1°F',
    '2°C','2°D','2°E','2°ADM',
    '3°B','3°C','3°D','3°ADM'
    ]

def get_allowed_salas ():
    """Retorna a lista de salas permitidas, preferindo o banco se disponível.
    Fallback para `app.config['ALLOWED_SALAS']` (salas.json) quando o DB não tiver dados.
    """
    try :
        salas =models .list_salas ()
        if salas :
            return salas 
    except Exception :
        pass 
    try :
        return app .config .get ('ALLOWED_SALAS',[])
    except Exception :
        return []


def login_required (f ):
    @wraps (f )
    def decorated (*args ,**kwargs ):
        if 'user_id'not in session and not session .get ('is_admin'):
            return redirect (url_for ('login'))
        return f (*args ,**kwargs )
    return decorated 



@app .route ('/api/upload_attachment',methods =['POST'])
@login_required 
def upload_attachment ():




    """Recebe upload de um arquivo e salva em `static/uploads/` retornando a URL pública.
    Retorna JSON: { ok: True, url: '/static/uploads/..' } ou { ok: False, error: '...' }
    """
    try :
        f =request .files .get ('file')
        if not f :
            return jsonify ({'ok':False ,'error':'Nenhum arquivo enviado'}),400 
        filename =secure_filename (f .filename or 'upload')
        if not filename :
            filename ='upload'
        blob =f .read ()
        mime =f .mimetype if hasattr (f ,'mimetype')else ''

        try :
            aid =models .create_prova_attachment_blob (filename =filename ,blob =blob ,mime =mime ,question_id =None ,prova_id =None )
            file_url =url_for ('get_prova_attachment',aid =aid )
            return jsonify ({'ok':True ,'url':file_url ,'id':aid })
        except Exception as e :

            try :
                upload_dir =os .path .join (app .static_folder or 'static','uploads')
                os .makedirs (upload_dir ,exist_ok =True )
                prefix =int (time .time ()*1000 )
                disk_name =f"{prefix }_{filename }"
                dest =os .path .join (upload_dir ,disk_name )
                with open (dest ,'wb')as out :
                    out .write (blob )
                file_url =url_for ('static',filename =f'uploads/{disk_name }')
                return jsonify ({'ok':True ,'url':file_url })
            except Exception :
                return jsonify ({'ok':False ,'error':str (e )}),500 
    except Exception as e :
        traceback .print_exc ()
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/attachment/<int:aid>')
@login_required 
def get_prova_attachment (aid ):



    """Serve o blob de anexo armazenado em DB; se não houver blob e existir URL, redireciona para ela."""
    try :
        rec =models .get_prova_attachment_by_id (aid )
        if not rec :
            return jsonify ({'ok':False ,'error':'Attachment not found'}),404 

        blob =rec .get ('blob')
        url =rec .get ('url')
        mime =rec .get ('mime')or 'application/octet-stream'
        filename =rec .get ('filename')or 'attachment'
        if blob :
            try :
                return send_file (io .BytesIO (blob ),mimetype =mime ,download_name =filename )
            except TypeError :

                return send_file (io .BytesIO (blob ),mimetype =mime )
        elif url :
            return redirect (url )
        else :
            return jsonify ({'ok':False ,'error':'No data for attachment'}),404 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/lunch',methods =['GET','POST'])
def api_lunch ():




    """GET: ?day=<segunda|terca|...> retorna ordem definida (lista de salas)
       POST: (admin) body JSON { day: 'segunda', order: ['1°A','1°B', ...] } salva apenas para esse dia.
    """
    try :
        import json as _json 
        if request .method =='GET':
            day =(request .args .get ('day')or '').strip ().lower ()
            if not day :
                return jsonify ({'ok':False ,'error':'Parâmetro day obrigatório'}),400 
            rec =models .get_schedule ('__LUNCH__')
            if not rec :
                return jsonify ({'ok':True ,'order':[]})
            try :

                raw =None 
                try :
                    raw =rec ['data']
                except Exception :
                    try :
                        raw =rec [2 ]
                    except Exception :
                        raw =None 
                data =_json .loads (raw )if raw else {}
            except Exception :
                data ={}
            lunch =data .get ('lunch')or {}
            order =lunch .get (day )or []
            return jsonify ({'ok':True ,'order':order })


        if not session .get ('is_admin'):
            return jsonify ({'ok':False ,'error':'Permissão negada'}),403 
        payload =request .get_json ()or {}
        day =(payload .get ('day')or '').strip ().lower ()
        order =payload .get ('order')
        if not day or not isinstance (order ,list ):
            return jsonify ({'ok':False ,'error':'Parâmetros inválidos'}),400 


        rec =models .get_schedule ('__LUNCH__')
        prev ={}
        if rec :
            try :
                raw =None 
                try :
                    raw =rec ['data']
                except Exception :
                    try :
                        raw =rec [2 ]
                    except Exception :
                        raw =None 
                prev =_json .loads (raw )or {}if raw else {}
            except Exception :
                prev ={}
        lunch =prev .get ('lunch')or {}
        lunch [day ]=order 
        prev ['lunch']=lunch 
        created_by =session .get ('admin_name')or 'admin'
        models .create_schedule ('__LUNCH__',_json .dumps (prev ),created_by )
        return jsonify ({'ok':True ,'message':'Ordem salva.'})
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/entregar/prova',methods =['POST'])
@login_required 
def api_entregar_prova ():



    """Recebe submissão de prova pelo aluno e salva no banco (answers como JSON)."""
    try :
        user =_get_user_row_from_session ()
        if not user :
            return jsonify ({'ok':False ,'error':'Usuário não autenticado'}),403 
        data =None 
        try :
            data =request .get_json (force =True )
        except Exception :
            data =request .form .to_dict ()if request .form else {}
        if not data :
            return jsonify ({'ok':False ,'error':'Requisição inválida'}),400 
        content_id =data .get ('content_id')or data .get ('contentId')
        try :
            content_id =int (content_id )
        except Exception :
            return jsonify ({'ok':False ,'error':'content_id inválido'}),400 
        answers =data .get ('answers')or []
        import json as _json 
        try :
            answers_json =_json .dumps (answers )
        except Exception :
            answers_json =_json .dumps (list (answers ))

        try :

            autograded_score =None 
            try :
                content =models .get_content_by_id (content_id )
                if content :
                    qraw =None 
                    try :
                        qraw =content ['questions']if 'questions'in content .keys ()else None 
                    except Exception :
                        try :
                            qraw =content .get ('questions')
                        except Exception :
                            qraw =None 
                    import json as _json 
                    parsed_qs =None 
                    try :
                        if qraw and isinstance (qraw ,str ):
                            parsed_qs =_json .loads (qraw )
                        elif qraw and isinstance (qraw ,(list ,tuple )):
                            parsed_qs =list (qraw )
                    except Exception :
                        parsed_qs =None 

                    if parsed_qs is not None :

                        only_assinalar =True 
                        for q in parsed_qs :
                            try :
                                if (q .get ('type')if isinstance (q ,dict )else (q ["type"]if isinstance (q ,(list ,tuple ))and len (q )>0 else None ))!='assinalar':
                                    only_assinalar =False 
                                    break 
                            except Exception :
                                only_assinalar =False 
                                break 

                        if only_assinalar :

                            amap ={}
                            try :
                                if isinstance (answers ,list ):
                                    for a in answers :
                                        if isinstance (a ,dict )and 'qname'in a :
                                            amap [a .get ('qname')]=a .get ('value')
                                        elif isinstance (a ,dict ):
                                            for k ,v in a .items ():
                                                amap [k ]=v 
                                elif isinstance (answers ,dict ):
                                    for k ,v in answers .items ():
                                        amap [k ]=v 
                            except Exception :
                                amap ={}


                            total =0.0 
                            try :
                                for idx ,q in enumerate (parsed_qs ):
                                    try :
                                        correct =None 
                                        points =1.0 
                                        if isinstance (q ,dict ):
                                            correct =q .get ('correct')
                                            points =float (q .get ('points')or 1 )
                                        else :

                                            try :
                                                correct =q ["correct"]
                                            except Exception :
                                                correct =None 
                                        key ='q_'+str (idx )
                                        if key in amap :
                                            ansv =amap .get (key )

                                            if ansv is not None and correct is not None and str (ansv )==str (correct ):
                                                total +=points 
                                    except Exception :
                                        continue 
                            except Exception :
                                total =0.0 

                            autograded_score =total 

            except Exception :
                autograded_score =None 

            models .save_prova_submission (content_id =content_id ,account_id =user ['id'],answers_json =answers_json ,score =(autograded_score if autograded_score is not None else None ))
        except Exception as e :
            return jsonify ({'ok':False ,'error':str (e )}),500 
        out ={'ok':True ,'message':'Submissão salva.'}
        if autograded_score is not None :
            out ['score']=autograded_score 
            out ['message']='Submissão salva e corrigida automaticamente.'
        return jsonify (out )
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/correcao/provas')
@login_required 
def api_correcao_provas ():



    """Retorna submissões de provas para uma sala (JSON). Query param: sala (opcional para admin)."""
    try :
        sala =request .args .get ('sala')or None 
        if not sala :
            user =_get_user_row_from_session ()
            sala =user ['sala']if user and 'sala'in user .keys ()else None 
        if not sala :
            return jsonify ([])
        content_id =request .args .get ('content_id')
        try :
            content_id =int (content_id )if content_id else None 
        except Exception :
            content_id =None 
        rows =models .get_prova_submissions_for_sala (sala ,content_id =content_id )

        status =request .args .get ('status')or None 
        if status :
            s =status .strip ().lower ()
            filtered =[]
            def _score_of (rec ):
                try :
                    return rec ['score']
                except Exception :
                    try :
                        return getattr (rec ,'score',None )
                    except Exception :
                        return None 
            for r in rows :
                try :
                    sc =_score_of (r )
                except Exception :
                    sc =None 
                if s in ('pendentes','pendente'):
                    if sc is None :
                        filtered .append (r )
                elif s in ('corrigidas','corrigida','corrigido'):
                    if sc is not None :
                        filtered .append (r )
                else :
                    filtered .append (r )
            rows =filtered 
        out =[]
        import json as _json 
        for r in rows :
            try :
                ans =None 
                try :
                    ans =_json .loads (r ['answers'])if r ['answers']else None 
                except Exception :
                    ans =r ['answers']
                out .append ({
                'id':r ['id'],
                'content_id':r ['content_id'],
                'account_id':r ['account_id'],
                'account_name':r ['account_name'],
                'account_email':r ['account_email'],
                'score':r ['score'],
                'submitted_at':r ['submitted_at'],
                'detail':ans 
                })
            except Exception :
                continue 
        return jsonify (out )
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 
@app .route ('/api/corrigir/prova',methods =['POST'])
@login_required 
def api_corrigir_prova ():
    """Atualiza a nota de uma submissão de prova (apenas admin)."""
    try :

        if not session .get ('is_admin'):
            return jsonify ({'ok':False ,'error':'Permissão negada'}),403 
        cargo =_get_effective_cargo_for_request ()
        if not _cargo_allows_kind (cargo ,'provas'):
            return jsonify ({'ok':False ,'error':'Permissão negada'}),403 
        data =None 
        try :
            data =request .get_json (force =True )
        except Exception :
            data =request .form .to_dict ()if request .form else {}
        if not data :
            return jsonify ({'ok':False ,'error':'Requisição inválida'}),400 
        content_id =data .get ('content_id')or data .get ('contentId')
        account_id =data .get ('account_id')or data .get ('accountId')or data .get ('account')
        try :
            content_id =int (content_id )
            account_id =int (account_id )
        except Exception :
            return jsonify ({'ok':False ,'error':'IDs inválidos'}),400 
        score =data .get ('score')
        per_q =data .get ('per_question_points')or data .get ('perQuestionPoints')or None 
        try :
            score =float (score )if score is not None and score !=''else None 
        except Exception :
            return jsonify ({'ok':False ,'error':'score inválido'}),400 
        sub =models .get_prova_submission (content_id ,account_id )
        if not sub :
            return jsonify ({'ok':False ,'error':'Submissão não encontrada'}),404 

        try :
            answers =sub ['answers']
        except Exception :
            try :

                answers =sub [3 ]
            except Exception :
                answers =None 

        try :
            if per_q and answers :
                try :
                    import json as _json 
                    parsed =_json .loads (answers )if isinstance (answers ,str )else answers 

                    if isinstance (parsed ,list ):
                        for entry in parsed :
                            if not isinstance (entry ,dict ):
                                continue 
                            qname =entry .get ('qname')or None 
                            if not qname :
                                continue 


                            if qname in per_q :
                                entry ['points_awarded']=float (per_q [qname ])
                            else :

                                try :
                                    if qname .startswith ('q_'):
                                        idx =qname [2 :]
                                        if idx in per_q :
                                            entry ['points_awarded']=float (per_q [idx ])
                                except Exception :
                                    pass 
                    elif isinstance (parsed ,dict ):
                        for k ,v in list (parsed .items ()):
                            if k in per_q :
                                try :
                                    parsed [k ]={'value':v ,'points_awarded':float (per_q [k ])}if not isinstance (v ,dict )else dict (v ,**{'points_awarded':float (per_q [k ])})
                                except Exception :
                                    pass 
                    answers =_json .dumps (parsed ,ensure_ascii =False )
                except Exception :

                    pass 

            models .save_prova_submission (content_id =content_id ,account_id =account_id ,answers_json =answers ,score =score )
        except Exception as e :
            return jsonify ({'ok':False ,'error':str (e )}),500 
        return jsonify ({'ok':True ,'message':'Nota atualizada.'})
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/minhas/notas')
@login_required 
def api_minhas_notas ():
    """Retorna as notas (submissoes) do usuário logado em formato JSON.
    Cada item: { content_id, title, score, submitted_at }
    """
    try :
        user =_get_user_row_from_session ()
        if not user :
            return jsonify ({'ok':False ,'error':'Usuário não autenticado'}),403 
        conn =models .get_conn ()
        cur =conn .cursor ()
        try :

            cur .execute ('''SELECT ps.content_id, ps.score, ps.submitted_at, c.title FROM prova_submissions ps LEFT JOIN contents c ON c.id = ps.content_id WHERE ps.account_id = ? AND ps.score IS NOT NULL ORDER BY ps.submitted_at DESC''',(user ['id'],))
            rows =cur .fetchall ()
            out =[]
            for r in rows :
                try :
                    out .append ({'content_id':r ['content_id'],'account_id':user ['id'],'title':r ['title']if 'title'in r .keys ()else (r [2 ]if len (r )>2 else ''),'score':(r ['score']if r ['score']is not None else None ),'submitted_at':r ['submitted_at']})
                except Exception :
                    try :
                        out .append ({'content_id':r [0 ],'account_id':user ['id'],'title':r [3 ]if len (r )>3 else '','score':r [2 ],'submitted_at':r [1 ]})
                    except Exception :
                        continue 
            return jsonify (out )
        finally :
            conn .close ()
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .context_processor 
def inject_user_and_avatar ():
    """Injeta `user` e `avatar_url` em todos os templates.

    Retorna um dicionário com chaves `user` (objeto SimpleNamespace ou None),
    `avatar_url` (string ou None) e `allowed_salas` (lista).
    """
    user_obj =None 
    avatar_url =None 
    try :
        if session .get ('is_admin'):
            aid =session .get ('admin_id')
            admin_row =None 
            try :
                if aid :
                    admin_row =models .get_admin_by_id (aid )
            except Exception :
                admin_row =None 

            if admin_row :
                try :
                    user_obj =SimpleNamespace (**dict (admin_row ))
                except Exception :

                    user_obj =SimpleNamespace (
                    id =admin_row [0 ],
                    email =(admin_row [1 ]if len (admin_row )>1 else (session .get ('admin_email')or None )),
                    name =(admin_row [2 ]if len (admin_row )>2 else (session .get ('admin_name')or 'ADM')),
                    sala ='ADM',
                    avatar_filename =(admin_row [3 ]if len (admin_row )>3 else None )
                    )
            else :
                user_obj =SimpleNamespace (
                name =(session .get ('admin_name')or 'ADM'),
                email =(session .get ('admin_email')or None ),
                sala ='ADM',
                avatar_filename =None 
                )

            try :
                if aid :
                    avatar_url =url_for ('admin_avatar',aid =aid )
            except Exception :
                avatar_url =None 
        else :
            uid =session .get ('user_id')
            if uid :
                row =models .get_user_by_id (uid )
                if row :
                    try :
                        user_obj =SimpleNamespace (**dict (row ))
                    except Exception :
                        user_obj =SimpleNamespace (
                        id =(row [0 ]if len (row )>0 else None ),
                        email =(row [1 ]if len (row )>1 else None ),
                        name =(row [2 ]if len (row )>2 else None ),
                        sala =(row [3 ]if len (row )>3 else None ),
                        avatar_filename =(row ['avatar_filename']if isinstance (row ,dict )and 'avatar_filename'in row else None )
                        )
                    try :

                        avatar_url =url_for ('avatar',uid =user_obj .id )
                    except Exception :
                        avatar_url =None 
    except Exception :
        user_obj =None ;avatar_url =None 

    try :
        allowed =get_allowed_salas ()
    except Exception :
        allowed =[]
    return {'user':user_obj ,'avatar_url':avatar_url ,'allowed_salas':allowed }


def _get_user_row_from_session ():
    """Retorna a row do usuário atual baseada em `session['user_id']` ou None.
    Usa `session.get` para evitar KeyError quando uma sessão admin está ativa sem user_id.
    """
    try :
        uid =session .get ('user_id')
        if uid :
            return models .get_user_by_id (uid )
    except Exception :
        pass 
    return None 


def admin_required (f ):
    @wraps (f )
    def decorated (*args ,**kwargs ):
        if session .get ('is_admin'):
            return f (*args ,**kwargs )
        key =request .args .get ('key')or request .form .get ('key')

        admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
        if key and key in [v for v in admin_keys .values ()if v ]:
            return f (*args ,**kwargs )
        next_url =request .url 
        return redirect (url_for ('admin_login',next =next_url ))
    return decorated 


def _get_cargo_for_key (key :str ):
    if not key :
        return None 
    admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
    for cargo ,k in (admin_keys .items ()if isinstance (admin_keys ,dict )else []):
        try :
            if k and key ==k :
                return cargo 
        except Exception :
            continue 
    return None 


def _cargo_allows_kind (cargo :str ,kind :str )->bool :
    if not cargo :
        return False 
    cargo =str (cargo ).strip ().lower ()
    kind =(kind or '').strip ().lower ()
    if cargo =='moderador':
        return True 
    if cargo =='professor':

        return kind in ('atividades','trabalhos','provas','prova')
    if cargo =='coordenacao':

        return kind in ('aula','eventos','reunioes','divulgacao')
    return False 


def _get_effective_cargo_for_request ():

    if session .get ('is_admin'):
        return session .get ('admin_cargo')

    key =request .form .get ('key')or request .args .get ('key')or request .values .get ('key')
    return _get_cargo_for_key (key )


def _require_kind_permission_or_403 (kind :str ):
    cargo =_get_effective_cargo_for_request ()
    if not _cargo_allows_kind (cargo ,kind ):
        abort (403 )


def _require_moderador_or_403 ():
    cargo =_get_effective_cargo_for_request ()
    if str (cargo ).strip ().lower ()!='moderador':
        abort (403 )


try :
    from markupsafe import escape as _escape 
except Exception :
    from html import escape as _escape 

def sanitize_html (s ):
    if s is None :
        return ''
    return _escape (s )


def extract_subjects_list (rows ):
    """Extrai uma lista de possíveis matérias a partir de uma lista de sqlite3.Row (titles/bodies).
    Retorna lista deduplicada por ordem de ocorrência (heurística leve).
    """
    import re 
    import html 
    from unicodedata import normalize 

    STOPWORDS =set (x .lower ()for x in [
    'trabalho','trabalhos','atividade','atividades','entrega','entregas','tarefa','tarefas',
    'de','da','do','para','com','e','o','a','as','os','em','sua','sua','seu','seus',
    'strong','div','p','matéria','materia','matérias','materias','entrega','prazo'
    ])

    texts =[]
    for r in rows :
        try :
            title =r ['title']if 'title'in r .keys ()else (r [3 ]if len (r )>3 else '')
        except Exception :
            title =''
        try :
            body =r ['body']if 'body'in r .keys ()else (r [4 ]if len (r )>4 else '')
        except Exception :
            body =''
        try :
            title =html .unescape (re .sub (r'<[^>]+>',' ',str (title )))
        except Exception :
            title =str (title )
        try :
            body =html .unescape (re .sub (r'<[^>]+>',' ',str (body )))
        except Exception :
            body =str (body )
        if title :
            texts .append (title )
        if body :
            texts .append (body )
    if not texts :
        return []
    combined =' '.join (texts )
    combined_norm =normalize ('NFKC',combined )
    tokens =re .findall (r"[A-Za-zÀ-ÖØ-öø-ÿ]{3,40}",combined_norm )
    freq ={}
    display ={}
    for tkn in tokens :
        tl =tkn .strip ()
        if len (tl )<3 :continue 
        key =tl .lower ()
        if key in STOPWORDS :continue 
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


@app .route ('/')
@login_required 
def index ():
    user =None 
    row =_get_user_row_from_session ()
    if row :
        try :
            user =SimpleNamespace (**dict (row ))
        except Exception :
            user =row 
    return render_template ('index.html',user =user )

@app .route ('/conteudo/aula')
@login_required 
def conteudo_aula ():
    user =_get_user_row_from_session ()
    if session .get ('is_admin'):
        sala =request .args .get ('sala')or (user ['sala']if user else None )
    else :
        sala =user ['sala']if user else None 

    filt =request .args .get ('filter')or None 

    contents =[]
    if sala or session .get ('is_admin'):
        if session .get ('is_admin')and not sala :
            rows =models .get_contents ('aula')
        else :
            rows =models .get_contents_for_sala (sala ,'aula')
        contents =rows if rows else []

    if filt :
        f =filt .lower ()

        if f =='horario':
            filtered_contents =[r for r in contents if r ['subkind']=='horario']
            return render_template ('aula_horario_fragment.html',sala =sala ,contents =filtered_contents )
        elif f =='observacoes':
            filtered_contents =[r for r in contents if r ['subkind']=='observacoes']
            return render_template ('aula_organizacao_almoco_fragment.html',sala =sala ,contents =filtered_contents )

    return render_template ('aula_conteudo.html',sala =sala ,contents =contents )

@app .route ('/conteudo/atividades')
@login_required 
def conteudo_atividades ():
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    materia =request .args .get ('materia')or None 
    filt =request .args .get ('filter')or None 
    contents =[]
    if (sala or session .get ('is_admin'))and (filt or materia ):
        if session .get ('is_admin')and not sala :
            rows =models .get_contents ('atividades')
        else :
            rows =models .get_contents_for_sala (sala ,'atividades')
        if materia :
            m =materia .strip ().lower ()
            try :
                contents =[r for r in rows if (r ['title']and m in (r ['title']or '').lower ())or (r ['body']and m in (r ['body']or '').lower ())]
            except Exception :
                contents =rows 
        else :
            try :
                def get_subkind (c ):
                    try :
                        if isinstance (c ,dict ):
                            return c .get ('subkind')
                        return c [10 ]if len (c )>10 else None 
                    except Exception :
                        return None 

                if filt and filt .lower ()=='trabalhos':
                    contents =[r for r in rows if (get_subkind (r )or '').lower ()=='trabalhos']
                elif filt and filt .lower ()=='minhas':
                    contents =[r for r in rows if (get_subkind (r )or '').lower ()in ('','atividades')]
                else :
                    contents =rows 
            except Exception :
                contents =rows 
    if materia :
        return render_template ('atividades_materia_conteudo.html',sala =sala ,contents =contents ,materia =materia )
    if filt and filt .lower ()=='trabalhos':
        return render_template ('atividades_trabalhos.html',sala =sala ,contents =contents )
    if filt and filt .lower ()=='minhas':
        return render_template ('atividades_minhas.html',sala =sala ,contents =contents )
    def extract_subjects_from_rows (rows ):
        import re 
        candidates =[]
        texts =[]
        for r in rows :
            try :
                title =r ['title']if 'title'in r .keys ()else (r [3 ]if len (r )>3 else '')
            except Exception :
                title =''
            try :
                body =r ['body']if 'body'in r .keys ()else (r [4 ]if len (r )>4 else '')
            except Exception :
                body =''
            if title :
                texts .append (title )
            if body :
                texts .append (body )

        for t in texts :
            if not t :continue 
            s =' '.join (t .split ())
            m =re .search (r"Trabalho(?: de|:)?\s+(.{1,60}?)($|:|\.|,)",s ,re .I )
            if m :
                subj =m .group (1 ).strip ()
                subj =re .sub (r"[\x00-\x1f\x7f\ufffd]+",' ',subj ).strip ()
                if subj :
                    candidates .append (subj )
        if candidates :
            seen =set ();out =[]
            for c in candidates :
                k =c .lower ()
                if k in seen :continue 
                seen .add (k );out .append (c )
            return out 

        if not texts :
            return []
        combined =' '.join (texts )
        tokens =re .findall (r"[A-Za-zÀ-ÖØ-öø-ÿ]{3,40}",combined )
        freq ={}
        display ={}
        for tkn in tokens :
            tl =tkn .strip ()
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

    subjects =extract_subjects_from_rows (contents )
    return render_template ('atividades_conteudo.html',sala =sala ,contents =contents ,active_filter =(filt .lower ()if filt else None ),is_partial =True ,subjects =subjects )


@app .route ('/conteudo/trabalhos')
@login_required 
def conteudo_trabalhos ():
    """Fragmento de conteúdos para a vista de Trabalhos (usado pelo carregamento AJAX).
    Aceita query param `materia` para filtrar resultados.
    Busca conteúdos com kind='atividades' e subkind='trabalhos'.
    """
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    materia =request .args .get ('materia')or None 
    contents =[]
    if sala or session .get ('is_admin'):
        if session .get ('is_admin')and not sala :
            rows =models .get_contents ('atividades')
        else :
            rows =models .get_contents_for_sala (sala ,'atividades')
        try :
            def get_subkind (c ):
                try :
                    if isinstance (c ,dict ):
                        return c .get ('subkind')
                    return c [10 ]if len (c )>10 else None 
                except Exception :
                    return None 

            trabalhos_rows =[r for r in rows if (get_subkind (r )or '').lower ()=='trabalhos']
            if materia :
                m =materia .strip ().lower ()
                contents =[r for r in trabalhos_rows if (r .get ('title')if isinstance (r ,dict )else (r [3 ]if len (r )>3 else ''))and m in ((r .get ('title')if isinstance (r ,dict )else (r [3 ]if len (r )>3 else ''))or '').lower ()or (r .get ('body')if isinstance (r ,dict )else (r [4 ]if len (r )>4 else ''))and m in ((r .get ('body')if isinstance (r ,dict )else (r [4 ]if len (r )>4 else ''))or '').lower ()]
            else :
                contents =trabalhos_rows 
        except Exception :
            contents =rows 
    def extract_subjects_from_rows (rows ):
        import re 
        texts =[]
        for r in rows :
            try :
                title =r ['title']if 'title'in r .keys ()else (r [3 ]if len (r )>3 else '')
            except Exception :
                title =''
            try :
                body =r ['body']if 'body'in r .keys ()else (r [4 ]if len (r )>4 else '')
            except Exception :
                body =''
            if title :
                texts .append (title )
            if body :
                texts .append (body )

        candidates =[]
        for t in texts :
            if not t :continue 
            s =' '.join (t .split ())
            m =re .search (r"Trabalho(?: de|:)?\s+(.{1,60}?)($|:|\.|,)",s ,re .I )
            if m :
                subj =m .group (1 ).strip ()
                subj =re .sub (r"[\x00-\x1f\x7f\ufffd]+",' ',subj ).strip ()
                if subj :
                    candidates .append (subj )
        if candidates :
            seen =set ();out =[]
            for c in candidates :
                k =c .lower ()
                if k in seen :continue 
                seen .add (k );out .append (c )
            return out 

        if not texts :
            return []
        combined =' '.join (texts )
        tokens =re .findall (r"[A-Za-zÀ-ÖØ-öø-ÿ]{3,40}",combined )
        freq ={}
        display ={}
        for tkn in tokens :
            tl =tkn .strip ()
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

    subjects =extract_subjects_from_rows (contents )
    return render_template ('trabalhos_conteudo.html',sala =sala ,contents =contents ,active_filter ='trabalhos',is_partial =True ,subjects =subjects )


@app .route ('/conteudo/provas')
@login_required 
def conteudo_provas ():
    """Fragmento de conteúdos para a vista de Provas (usado pelo carregamento AJAX).
    Aceita query param `materia` para filtrar resultados.
    Busca conteúdos com kind='atividades' e subkind='provas'.
    """
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    materia =request .args .get ('materia')or None 
    contents =[]
    if sala or session .get ('is_admin'):

        if session .get ('is_admin')and not sala :
            rows =models .get_contents ('provas')
        else :
            rows =models .get_contents_for_sala (sala ,'provas')
        try :
            if materia :
                m =materia .strip ().lower ()
                contents =[r for r in rows if ((r .get ('title')if isinstance (r ,dict )else (r [3 ]if len (r )>3 else ''))and m in ((r .get ('title')if isinstance (r ,dict )else (r [3 ]if len (r )>3 else ''))or '').lower ())or ((r .get ('body')if isinstance (r ,dict )else (r [4 ]if len (r )>4 else ''))and m in ((r .get ('body')if isinstance (r ,dict )else (r [4 ]if len (r )>4 else ''))or '').lower ())]
            else :
                contents =rows 
        except Exception :
            contents =rows 
    def extract_subjects_from_rows (rows ):
        import re 
        texts =[]
        for r in rows :
            try :
                title =r ['title']if 'title'in r .keys ()else (r [3 ]if len (r )>3 else '')
            except Exception :
                title =''
            try :
                body =r ['body']if 'body'in r .keys ()else (r [4 ]if len (r )>4 else '')
            except Exception :
                body =''
            if title :
                texts .append (title )
            if body :
                texts .append (body )


        candidates =[]
        for t in texts :
            if not t :continue 
            s =' '.join (t .split ())
            m =re .search (r"Prova(?: de|:)?\s+(.{1,60}?)($|:|\.|,)",s ,re .I )
            if m :
                subj =m .group (1 ).strip ()
                subj =re .sub (r"[\x00-\x1f\x7f\ufffd]+",' ',subj ).strip ()
                if subj :
                    candidates .append (subj )
        if candidates :
            seen =set ();out =[]
            for c in candidates :
                k =c .lower ()
                if k in seen :continue 
                seen .add (k );out .append (c )
            return out 

        if not texts :
            return []
        combined =' '.join (texts )
        tokens =re .findall (r"[A-Za-zÀ-ÖØ-öø-ÿ]{3,40}",combined )
        freq ={}
        display ={}
        for tkn in tokens :
            tl =tkn .strip ()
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


    try :

        contents =[dict (r )if hasattr (r ,'keys')else r for r in contents ]
        if user and not session .get ('is_admin'):
            for i ,it in enumerate (contents ):
                try :
                    cid =it ['id']if 'id'in it .keys ()else (it [0 ]if len (it )>0 else None )
                    if cid :
                        sub =models .get_prova_submission (cid ,user ['id'])
                        if sub :
                            try :
                                it ['submitted']=True 
                            except Exception :
                                pass 
                except Exception :
                    continue 
    except Exception :
        pass 

    subjects =extract_subjects_from_rows (contents )
    return render_template ('provas_conteudo.html',sala =sala ,contents =contents ,active_filter ='provas',is_partial =True ,subjects =subjects )

@app .route ('/aula')
def aula ():
    return render_template ('aula.html')

@app .route ('/atividades')
def atividades ():
    user =None 
    contents =[]
    active_filter =None 
    row =_get_user_row_from_session ()

    if session .get ('is_admin'):
        sala =None 
        contents =models .get_contents ('atividades')
    elif row :
        user =row 
        sala =user ['sala']if user else None 
        materia =request .args .get ('materia')or None 
        filt =request .args .get ('filter')or None 
        if sala and (filt or materia ):
            rows =models .get_contents_for_sala (sala ,'atividades')
            if materia :
                m =materia .strip ().lower ()
                contents =[r for r in rows if (r ['title']and m in (r ['title']or '').lower ())or (r ['body']and m in (r ['body']or '').lower ())]
            else :
                try :
                    if filt and filt .lower ()=='trabalhos':
                        contents =[r for r in rows if r .get ('subkind','').lower ()=='trabalhos']
                    elif filt and filt .lower ()=='minhas':
                        contents =[r for r in rows if r .get ('subkind','').lower ()in ('','atividades')]
                    else :
                        contents =rows 
                except Exception :
                    contents =rows 
            active_filter =(filt .lower ()if filt else None )

    subjects =extract_subjects_list (contents )if contents else None 
    return render_template ('atividades.html',contents =contents ,active_filter =active_filter ,subjects =subjects )


@app .route ('/trabalhos')
def trabalhos ():
    """Página completa para Trabalhos (filtra conteúdos de 'atividades' com subkind='trabalhos')."""
    user =None 
    contents =[]
    sala =None 
    row =_get_user_row_from_session ()

    if session .get ('is_admin'):
        rows =models .get_contents ('atividades')
        try :
            contents =[r for r in rows if r .get ('subkind','').lower ()=='trabalhos']
        except Exception :
            contents =rows 
    elif row :
        user =row 
        sala =user ['sala']if user else None 
        materia =request .args .get ('materia')or None 
        if sala :
            rows =models .get_contents_for_sala (sala ,'atividades')
            try :
                trabalhos_rows =[r for r in rows if r .get ('subkind','').lower ()=='trabalhos']
                if materia :
                    m =materia .strip ().lower ()
                    contents =[r for r in trabalhos_rows if (r ['title']and m in (r ['title']or '').lower ())or (r ['body']and m in (r ['body']or '').lower ())]
                else :
                    contents =trabalhos_rows 
            except Exception :
                contents =rows 

    subjects =extract_subjects_list (contents )if contents else None 
    return render_template ('trabalhos.html',sala =sala ,contents =contents ,active_filter ='trabalhos',subjects =subjects )


@app .route ('/provas')
def provas ():
    """Página completa para Provas (agora usando kind='provas')."""
    user =None 
    contents =[]
    sala =None 
    row =_get_user_row_from_session ()

    if session .get ('is_admin'):
        rows =models .get_contents ('provas')
        try :
            contents =rows 
        except Exception :
            contents =rows 
    elif row :
        user =row 
        sala =user ['sala']if user else None 
        materia =request .args .get ('materia')or None 
        if sala :
            rows =models .get_contents_for_sala (sala ,'provas')
            try :
                if materia :
                    m =materia .strip ().lower ()
                    contents =[r for r in rows if (r ['title']and m in (r ['title']or '').lower ())or (r ['body']and m in (r ['body']or '').lower ())]
                else :
                    contents =rows 
            except Exception :
                contents =rows 

        try :
            if row and not session .get ('is_admin'):
                contents =[dict (r )if hasattr (r ,'keys')else r for r in contents ]
                for it in contents :
                    try :
                        cid =it ['id']if 'id'in it .keys ()else (it [0 ]if len (it )>0 else None )
                        if cid :
                            sub =models .get_prova_submission (cid ,row ['id'])
                            if sub :
                                it ['submitted']=True 
                    except Exception :
                        continue 
        except Exception :
            pass 

    subjects =extract_subjects_list (contents )if contents else None 
    return render_template ('provas.html',sala =sala ,contents =contents ,active_filter ='provas',subjects =subjects )


@app .route ('/conteudo/inicio')
@login_required 
def conteudo_inicio_page ():
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    user_obj =None 
    try :
        if user :
            user_obj =SimpleNamespace (**dict (user ))
    except Exception :
        user_obj =None 
    return render_template ('inicio_conteudo.html',sala =sala ,user =user_obj )

@app .route ('/inicio')
def inicio_page ():
    user =None 
    row =_get_user_row_from_session ()
    if row :
        try :
            user =SimpleNamespace (**dict (row ))
        except Exception :
            user =row 
    return render_template ('inicio.html',user =user )
@app .route ('/login',methods =['GET','POST'])
def login ():
    """Login de usuários (Aluno).

    Comportamento alterado para mostrar uma página de escolha quando a rota é acessada via GET sem
    o parâmetro de query `as`. Se `?as=aluno` for fornecido, mostramos o formulário tradicional de login.
    O botão de ADM deve apontar para `/admin/login`.
    """
    role =(request .args .get ('as')or request .form .get ('as')or '').strip ().lower ()

    if request .method =='GET'and not role :
        return render_template ('choose_login.html')

    error =None 
    allowed_salas =get_allowed_salas ()
    email =''
    name =''
    sala =''
    field_errors ={}
    if request .method =='POST':
        email =(request .form .get ('email')or '').strip ()
        password =(request .form .get ('password')or '')
        sala =(request .form .get ('sala')or '').strip ()
        user =models .verify_user_email (email ,password )
        if user :
            session ['user_id']=user ['id']if 'id'in user .keys ()else user [0 ]
            try :
                session ['last_activity']=int (time .time ())
            except Exception :
                pass 
            return redirect (url_for ('index'))
        else :
            error ='Credenciais inválidas'

    show_sala =False 
    try :
        if email :
            existing =models .get_user_by_email (email )
            if existing :
                sala_val =existing ['sala']if 'sala'in existing .keys ()else (existing [3 ]if len (existing )>3 else '')
                show_sala =(sala_val is None or sala_val =='')
    except Exception :
        show_sala =False 

    return render_template ('login.html',error =error ,email =email ,allowed_salas =get_allowed_salas (),show_sala =show_sala )


@app .route ('/signup',methods =['GET','POST'])
def signup ():
    """Cadastro rápido de usuário via formulário (usado pelo template signup.html).
    Em POST tenta criar o usuário e faz login automático; em GET exibe o formulário.
    """
    error =None 
    allowed_salas =get_allowed_salas ()
    email =''
    name =''
    sala =''
    field_errors ={}

    if request .method =='POST':
        email =(request .form .get ('email')or '').strip ()
        name =(request .form .get ('name')or '').strip ()or ''
        sala =(request .form .get ('sala')or '').strip ()or ''
        password =(request .form .get ('password')or '')
        password2 =(request .form .get ('password2')or '')

        def _is_printable_ascii (value ):
            try :
                return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
            except Exception :
                return False 


        if email and not _is_printable_ascii (email ):
            field_errors ['email']='Caracteres não permitidos estão sendo utilizados'
        if name and not _is_printable_ascii (name ):
            field_errors ['name']='Caracteres não permitidos estão sendo utilizados'
        if sala and not _is_printable_ascii (sala ):
            field_errors ['sala']='Caracteres não permitidos estão sendo utilizados'
        if not email :
            field_errors ['email']='Email é obrigatório'
        if not sala :
            field_errors ['sala']='Sala é obrigatória'
        if password and len (password )<8 :
            field_errors ['password']='Senha muito curta'
        if password !=password2 :
            field_errors ['password2']='As senhas não coincidem'

        if not field_errors :
            try :
                models .init_db ()
                uid =models .create_user (email ,name ,sala ,password )
                session ['user_id']=uid 
                try :
                    session ['last_activity']=int (time .time ())
                except Exception :
                    pass 
                return redirect (url_for ('index'))
            except sqlite3 .IntegrityError :
                field_errors ['email']='Este e-mail já está cadastrado. Faça login ou use um e-mail diferente.'
                error ='E-mail já cadastrado'
            except Exception as e :
                error ='Erro ao criar usuário: '+str (e )

    return render_template ('signup.html',error =error ,email =email ,name =name ,sala =sala ,
    field_errors =field_errors ,allowed_salas =allowed_salas )


@app .route ('/api/check_email')
def api_check_email ():
    email =request .args .get ('email')or ''
    if not email :
        return {'exists':False ,'needs_sala':False }
    user =models .get_user_by_email (email )
    if not user :
        return {'exists':False ,'needs_sala':False }
    sala =user ['sala']if 'sala'in user .keys ()else ''
    needs =(sala is None or sala =='')
    return {'exists':True ,'needs_sala':bool (needs )}


@app .route ('/logout')
def logout ():
    session .clear ()
    return redirect (url_for ('index'))


@app .route ('/api/logout',methods =['POST','GET'])
def api_logout ():
    """Endpoint leve para permitir logout via fetch/sendBeacon do cliente."""
    try :
        session .clear ()
    except Exception :
        pass 
    return jsonify ({'ok':True })


@app .route ('/perfil')
@login_required 
def perfil ():

    user_obj =None 
    avatar_url =None 
    try :
        if session .get ('is_admin'):
            aid =session .get ('admin_id')

            try :
                admin_row =models .get_admin_by_id (aid )
            except Exception :
                admin_row =None 
            if admin_row :
                try :
                    user_obj =SimpleNamespace (**dict (admin_row ))
                except Exception :

                    try :
                        user_obj =SimpleNamespace (id =admin_row [0 ],email =admin_row [1 ],name =(admin_row ['name']if 'name'in admin_row .keys ()else (admin_row [2 ]if len (admin_row )>2 else (session .get ('admin_name')or 'ADM'))),sala ='ADM',avatar_filename =(admin_row .get ('avatar_filename')if isinstance (admin_row ,dict )else None ))
                    except Exception :
                        user_obj =SimpleNamespace (name =(session .get ('admin_name')or 'ADM'),email =None ,sala ='ADM',avatar_filename =None )
            else :
                user_obj =SimpleNamespace (name =(session .get ('admin_name')or 'ADM'),email =None ,sala ='ADM',avatar_filename =None )
            try :
                avatar_url =url_for ('admin_avatar',aid =aid )
            except Exception :
                avatar_url =None 
        else :
            row =_get_user_row_from_session ()
            try :
                if row :
                    user_obj =SimpleNamespace (**dict (row ))
            except Exception :
                user_obj =None 
            avatar_url =_avatar_url_for_user (user_obj )
    except Exception :
        user_obj =None ;avatar_url =None 
    return render_template ('perfil.html',user =user_obj ,avatar_url =avatar_url )


@app .route ('/perfil/<int:uid>')
def perfil_public (uid :int ):
    """Página pública de perfil para um usuário identificado por `uid`.
    Não requer sessão — útil para visualizar a foto/sala/email de um usuário após logout.
    """
    try :
        row =models .get_user_by_id (uid )
        if not row :
            abort (404 )
        try :
            user_obj =SimpleNamespace (**dict (row ))
        except Exception :
            user_obj =None 
        avatar_url =_avatar_url_for_user (user_obj )
        return render_template ('perfil.html',user =user_obj ,avatar_url =avatar_url )
    except Exception :
        abort (500 )


def _ensure_avatar_dir ():
    base =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars')
    os .makedirs (base ,exist_ok =True )
    return base 


def _clean_old_avatars (user_id :int ,keep_filename :str =None ):
    """Remove arquivos antigos de avatar do usuário.

    Comportamento:
    - Se keep_filename fornecido, preserva esse arquivo.
    - Mantém as N versões mais recentes conforme app.config['AVATAR_KEEP_VERSIONS'] (padrão 1).
    """
    try :
        base =_ensure_avatar_dir ()
        all_files =[f for f in os .listdir (base )if f .startswith (str (user_id ))]
        if not all_files :
            return 
        files_with_mtime =[]
        for fname in all_files :
            try :
                p =os .path .join (base ,fname )
                m =os .path .getmtime (p )
                files_with_mtime .append ((fname ,m ))
            except Exception :
                files_with_mtime .append ((fname ,0 ))
        files_with_mtime .sort (key =lambda x :x [1 ])
        keep_last =int (app .config .get ('AVATAR_KEEP_VERSIONS',1 )or 1 )
        preserved =set ()
        if keep_filename :
            preserved .add (keep_filename )
        for fname ,_ in files_with_mtime [-keep_last :]:
            preserved .add (fname )
        for fname ,_ in files_with_mtime :
            if fname in preserved :
                continue 
            try :
                os .remove (os .path .join (base ,fname ))
            except Exception :
                pass 
    except Exception :
        pass 


def _clean_all_avatars_worker (interval_hours :int =24 ):
    """Worker que periodicamente varre todos os avatares e mantém N versões por usuário."""
    try :
        base =_ensure_avatar_dir ()
    except Exception :
        base =None 
    while True :
        try :
            if base and os .path .isdir (base ):
                files =os .listdir (base )
                users ={}
                try :
                    db_refs =set (models .get_all_avatar_filenames ()or [])
                except Exception :
                    db_refs =set ()
                preserved_global =set (db_refs )
                for f in files :
                    prefix =None 
                    for i ,ch in enumerate (f ):
                        if not ch .isdigit ():
                            prefix =f [:i ]
                            break 
                    if prefix is None or prefix =='':
                        continue 
                    users .setdefault (prefix ,[]).append (f )
                for uid ,flist in users .items ():
                    flist_with_mtime =[]
                    for fname in flist :
                        try :
                            p =os .path .join (base ,fname )
                            m =os .path .getmtime (p )
                            flist_with_mtime .append ((fname ,m ))
                        except Exception :
                            flist_with_mtime .append ((fname ,0 ))
                    flist_with_mtime .sort (key =lambda x :x [1 ])
                    keep_last =int (app .config .get ('AVATAR_KEEP_VERSIONS',1 )or 1 )
                    to_preserve =set ([fname for fname ,_ in flist_with_mtime [-keep_last :]])
                    to_preserve .update (db_refs )
                    preserved_global .update (to_preserve )
                    for fname ,_ in flist_with_mtime :
                        if fname in to_preserve :
                            continue 
                        try :
                            os .remove (os .path .join (base ,fname ))
                        except Exception :
                            pass 
                try :
                    for f in files :
                        if f in preserved_global :
                            continue 
                        try :
                            p =os .path .join (base ,f )
                            if os .path .exists (p ):
                                os .remove (p )
                        except Exception :
                            pass 
                except Exception :
                    pass 
        except Exception :
            pass 
        try :
            time .sleep (max (60 ,int (interval_hours )*3600 ))
        except Exception :
            time .sleep (3600 )


def _avatar_url_for_user (user_obj ):
    """Retorna a URL pública do avatar para o objeto `user_obj` (sqlite row ou namespace).
    Prioriza o avatar armazenado como BLOB no DB (rota `/avatar/<uid>`). Em fallback, tenta `avatar_filename` e arquivos estáticos.
    """
    try :
        uid =None 
        try :
            uid =user_obj .id 
        except Exception :
            try :
                uid =user_obj ['id']
            except Exception :
                uid =None 
        if not uid :
            return None 
        try :
            blob ,mime =models .get_user_avatar_blob (uid )
            if blob :
                return url_for ('avatar',uid =uid )
        except Exception :
            pass 

        try :
            fn =user_obj .avatar_filename if hasattr (user_obj ,'avatar_filename')else (user_obj ['avatar_filename']if 'avatar_filename'in user_obj .keys ()else None )
        except Exception :
            try :
                fn =user_obj ['avatar_filename']
            except Exception :
                fn =None 
        if fn :
            return url_for ('static',filename =f'uploads/avatars/{fn }')

        base =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars')
        if os .path .isdir (base ):
            for ext in ('png','jpg','jpeg','gif'):
                p =os .path .join (base ,f"{uid }.{ext }")
                if os .path .exists (p ):
                    return url_for ('static',filename =f'uploads/avatars/{os .path .basename (p )}')
    except Exception :
        return None 
    return None 




@app .route ('/settings',methods =['GET'])
@login_required 
def settings_page ():
    row =_get_user_row_from_session ()
    user_obj =None 
    try :
        if row :
            user_obj =SimpleNamespace (**dict (row ))
    except Exception :
        user_obj =None 
    avatar_url =_avatar_url_for_user (user_obj )
    return render_template ('admin_settings.html',user =user_obj ,avatar_url =avatar_url )


@app .route ('/admin/settings',methods =['GET'])
@admin_required 
def admin_settings_page ():
    """Página de configurações para administradores — reusa template `settings.html` mas persiste apenas em admin.db."""
    aid =session .get ('admin_id')
    if not aid :
        flash ('Sessão admin inválida')
        return redirect (url_for ('admin_login'))
    row =models .get_admin_by_id (aid )
    user_obj =None 
    try :
        if row :
            try :
                user_obj =SimpleNamespace (**dict (row ))
            except Exception :
                user_obj =SimpleNamespace (id =row [0 ],email =row [1 ],name =(row ['name']if 'name'in row .keys ()else (row [2 ]if len (row )>2 else '')))
    except Exception :
        user_obj =None 
    avatar_url =None 
    try :
        avatar_url =url_for ('admin_avatar',aid =aid )
    except Exception :
        avatar_url =None 


    is_ajax =(request .headers .get ('X-Requested-With')=='XMLHttpRequest')or (request .args .get ('fragment')=='1')
    if is_ajax :
        return render_template ('settings_fragment.html',user =user_obj ,avatar_url =avatar_url )
    return render_template ('settings.html',user =user_obj ,avatar_url =avatar_url )


@app .route ('/conteudo/settings')
@login_required 
def conteudo_settings ():
    """Fragmento parcial (AJAX) para injeção na SPA quando o usuário abre Configurações sem navegar fora da raiz."""
    row =_get_user_row_from_session ()
    user_obj =None 
    try :
        if row :
            user_obj =SimpleNamespace (**dict (row ))
    except Exception :
        user_obj =None 
    avatar_url =_avatar_url_for_user (user_obj )
    return render_template ('settings_fragment.html',user =user_obj ,avatar_url =avatar_url )


@app .route ('/settings/name',methods =['POST'])
@login_required 
def settings_change_name ():
    new_name =(request .form .get ('name')or '').strip ()
    if not new_name :
        flash ('Nome inválido')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Nome inválido'}),400 
        return redirect (url_for ('settings_page'))
    if not session .get ('user_id'):
        flash ('Ação não permitida para ADM')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Ação não permitida para ADM'}),403 
        return redirect (url_for ('index'))
    try :
        models .update_user_name (session ['user_id'],new_name )
        flash ('Nome atualizado com sucesso')
    except Exception as e :
        flash ('Erro ao atualizar nome: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao atualizar nome'}),500 
    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        try :

            updated =models .get_user_by_id (session ['user_id'])
            if updated :
                try :
                    name_val =updated ['name']if 'name'in updated .keys ()else (updated [2 ]if len (updated )>2 else new_name )
                except Exception :
                    name_val =new_name 
                try :
                    sala_val =updated ['sala']if 'sala'in updated .keys ()else (updated [3 ]if len (updated )>3 else '')
                except Exception :
                    sala_val =''
                try :
                    email_val =updated ['email']if 'email'in updated .keys ()else (updated [1 ]if len (updated )>1 else '')
                except Exception :
                    email_val =''
                return jsonify ({'ok':True ,'name':name_val ,'sala':sala_val ,'email':email_val })
        except Exception :

            return jsonify ({'ok':True ,'name':new_name ,'sala':''})
        return jsonify ({'ok':True ,'name':new_name ,'sala':''})
    return redirect (url_for ('settings_page'))


@app .route ('/settings/password',methods =['POST'])
@login_required 
def settings_change_password ():
    current =request .form .get ('current_password')or ''
    newpw =request .form .get ('new_password')or ''
    newpw2 =request .form .get ('new_password2')or ''
    if not newpw or newpw !=newpw2 :
        flash ('As senhas não coincidem ou são inválidas')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Senhas não coincidem ou inválidas'}),400 
        return redirect (url_for ('settings_page'))
    if not session .get ('user_id'):
        flash ('Ação não permitida para ADM')
        return redirect (url_for ('index'))
    user =models .get_user_by_id (session ['user_id'])
    if not user :
        flash ('Usuário não encontrado')
        return redirect (url_for ('settings_page'))
    try :
        if not check_password_hash (user ['password_hash'],current ):
            flash ('Senha atual incorreta')
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':False ,'error':'Senha atual incorreta'}),400 
            return redirect (url_for ('settings_page'))
    except Exception :
        flash ('Erro ao validar senha atual')
        return redirect (url_for ('settings_page'))
    try :
        ph =generate_password_hash (newpw )
        models .update_user_password (session ['user_id'],ph )
        flash ('Senha atualizada com sucesso')
    except Exception as e :
        flash ('Erro ao atualizar senha: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao atualizar senha'}),500 
    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        return jsonify ({'ok':True })
    return redirect (url_for ('settings_page'))


@app .route ('/settings/avatar',methods =['POST'])
@login_required 
def settings_upload_avatar ():
    if not session .get ('user_id'):
        flash ('Ação não permitida para ADM')
        return redirect (url_for ('index'))

    f =request .files .get ('avatar')
    if not f :
        flash ('Nenhum arquivo enviado')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Nenhum arquivo enviado'}),400 
        return redirect (url_for ('settings_page'))
    filename =secure_filename (f .filename or '')
    if not filename :
        flash ('Nome de arquivo inválido')
        return redirect (url_for ('settings_page'))
    allowed =('.png','.jpg','.jpeg','.gif')
    _ ,ext =os .path .splitext (filename .lower ())
    if ext not in allowed :
        flash ('Formato inválido. Use PNG/JPG/GIF.')
        return redirect (url_for ('settings_page'))

    db_ok =False 
    try :
        try :
            import importlib 
            PIL =importlib .import_module ('PIL')
            Image =importlib .import_module ('PIL.Image')
            ImageOps =importlib .import_module ('PIL.ImageOps')
            pil_available =True 
        except Exception :
            pil_available =False 

        f .stream .seek (0 )
        raw =f .stream .read ()
        out_bytes =raw 
        mime =f .mimetype or 'application/octet-stream'
        if pil_available :
            try :
                img =Image .open (io .BytesIO (raw ))
                img =ImageOps .exif_transpose (img )
                img =ImageOps .fit (img ,(400 ,400 ),Image .LANCZOS )
                if img .mode in ('RGBA','LA'):
                    background =PIL .Image .new ('RGB',img .size ,(255 ,255 ,255 ))
                    background .paste (img ,mask =img .split ()[-1 ])
                    img =background 
                else :
                    img =img .convert ('RGB')
                buf =io .BytesIO ()
                img .save (buf ,format ='JPEG',quality =85 ,optimize =True )
                out_bytes =buf .getvalue ()
                mime ='image/jpeg'
            except Exception :
                out_bytes =raw 
                mime =f .mimetype or 'application/octet-stream'

        try :
            models .set_user_avatar_blob (session ['user_id'],out_bytes ,mime )
            stored_blob ,stored_mime =models .get_user_avatar_blob (session ['user_id'])
            if stored_blob :
                db_ok =True 
        except Exception as e :
            try :
                print ('Erro ao gravar avatar BLOB no DB:',e )
            except Exception :
                pass 
            db_ok =False 

        try :
            _clean_old_avatars (session ['user_id'],keep_filename =None )
        except Exception :
            pass 

        flash ('Foto de perfil atualizada')
    except Exception as e :
        flash ('Erro ao salvar avatar: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao salvar avatar'}),500 
        return redirect (url_for ('settings_page'))

    avatar_url =None 
    try :
        avatar_url =url_for ('avatar',uid =session ['user_id'])
        avatar_url =avatar_url +('&'if '?'in avatar_url else '?')+'v='+str (int (time .time ()))
    except Exception :
        avatar_url =None 

    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        if not db_ok :
            return jsonify ({'ok':False ,'error':'Falha ao gravar avatar no DB'}),500 
        try :
            logging .debug ('returning avatar_url=%s db_ok=%s',avatar_url ,db_ok )
        except Exception :
            pass 
        return jsonify ({'ok':True ,'avatar_url':avatar_url })
    return redirect (url_for ('settings_page'))


@app .route ('/admin/settings/name',methods =['POST'])
@admin_required 
def admin_settings_change_name ():
    new_name =(request .form .get ('name')or '').strip ()
    if not new_name :
        flash ('Nome inválido')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Nome inválido'}),400 
        return redirect (url_for ('admin_settings_page'))
    aid =session .get ('admin_id')
    if not aid :
        flash ('Sessão admin inválida')
        return redirect (url_for ('admin_login'))
    try :
        models .update_admin_name (aid ,new_name )
        flash ('Nome administrativo atualizado com sucesso')
    except Exception as e :
        flash ('Erro ao atualizar nome: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao atualizar nome'}),500 
    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        try :
            updated =models .get_admin_by_id (aid )
            if updated :
                name_val =updated ['name']if 'name'in updated .keys ()else (updated [2 ]if len (updated )>2 else new_name )
                return jsonify ({'ok':True ,'name':name_val })
        except Exception :
            pass 
        return jsonify ({'ok':True ,'name':new_name })
    return redirect (url_for ('admin_settings_page'))


@app .route ('/admin/settings/password',methods =['POST'])
@admin_required 
def admin_settings_change_password ():
    current =request .form .get ('current_password')or ''
    newpw =request .form .get ('new_password')or ''
    newpw2 =request .form .get ('new_password2')or ''
    if not newpw or newpw !=newpw2 :
        flash ('As senhas não coincidem ou são inválidas')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Senhas não coincidem ou inválidas'}),400 
        return redirect (url_for ('admin_settings_page'))
    aid =session .get ('admin_id')
    if not aid :
        flash ('Sessão admin inválida')
        return redirect (url_for ('admin_login'))
    admin =models .get_admin_by_id (aid )
    if not admin :
        flash ('Conta admin não encontrada')
        return redirect (url_for ('admin_settings_page'))
    try :
        if not check_password_hash (admin ['password_hash'],current ):
            flash ('Senha atual incorreta')
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':False ,'error':'Senha atual incorreta'}),400 
            return redirect (url_for ('admin_settings_page'))
    except Exception :
        flash ('Erro ao validar senha atual')
        return redirect (url_for ('admin_settings_page'))
    try :
        ph =generate_password_hash (newpw )
        models .update_admin_password (aid ,ph )
        flash ('Senha administrativa atualizada com sucesso')
    except Exception as e :
        flash ('Erro ao atualizar senha: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao atualizar senha'}),500 
    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        return jsonify ({'ok':True })
    return redirect (url_for ('admin_settings_page'))


@app .route ('/admin/settings/avatar',methods =['POST'])
@admin_required 
def admin_settings_upload_avatar ():
    aid =session .get ('admin_id')
    if not aid :
        flash ('Sessão admin inválida')
        return redirect (url_for ('admin_login'))

    f =request .files .get ('avatar')
    if not f :
        flash ('Nenhum arquivo enviado')
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Nenhum arquivo enviado'}),400 
        return redirect (url_for ('admin_settings_page'))
    filename =secure_filename (f .filename or '')
    if not filename :
        flash ('Nome de arquivo inválido')
        return redirect (url_for ('admin_settings_page'))
    allowed =('.png','.jpg','.jpeg','.gif')
    _ ,ext =os .path .splitext (filename .lower ())
    if ext not in allowed :
        flash ('Formato inválido. Use PNG/JPG/GIF.')
        return redirect (url_for ('admin_settings_page'))

    db_ok =False 
    try :
        try :
            import importlib 
            PIL =importlib .import_module ('PIL')
            Image =importlib .import_module ('PIL.Image')
            ImageOps =importlib .import_module ('PIL.ImageOps')
            pil_available =True 
        except Exception :
            pil_available =False 

        f .stream .seek (0 )
        raw =f .stream .read ()
        out_bytes =raw 
        mime =f .mimetype or 'application/octet-stream'
        if pil_available :
            try :
                img =Image .open (io .BytesIO (raw ))
                img =ImageOps .exif_transpose (img )
                img =ImageOps .fit (img ,(400 ,400 ),Image .LANCZOS )
                if img .mode in ('RGBA','LA'):
                    background =PIL .Image .new ('RGB',img .size ,(255 ,255 ,255 ))
                    background .paste (img ,mask =img .split ()[-1 ])
                    img =background 
                else :
                    img =img .convert ('RGB')
                buf =io .BytesIO ()
                img .save (buf ,format ='JPEG',quality =85 ,optimize =True )
                out_bytes =buf .getvalue ()
                mime ='image/jpeg'
            except Exception :
                out_bytes =raw 
                mime =f .mimetype or 'application/octet-stream'

        try :
            models .set_admin_avatar_blob (aid ,out_bytes ,mime )
            stored_blob ,stored_mime =models .get_admin_avatar_blob (aid )
            if stored_blob :
                db_ok =True 
        except Exception as e :
            try :
                print ('Erro ao gravar avatar admin BLOB no DB:',e )
            except Exception :
                pass 
            db_ok =False 

        try :
            _clean_old_avatars (aid ,keep_filename =None )
        except Exception :
            pass 

        flash ('Foto de perfil administrativa atualizada')
    except Exception as e :
        flash ('Erro ao salvar avatar: '+str (e ))
        if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
            return jsonify ({'ok':False ,'error':'Erro ao salvar avatar'}),500 
        return redirect (url_for ('admin_settings_page'))

    avatar_url =None 
    try :
        avatar_url =url_for ('admin_avatar',aid =aid )
        avatar_url =avatar_url +('&'if '?'in avatar_url else '?')+'v='+str (int (time .time ()))
    except Exception :
        avatar_url =None 

    if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
        if not db_ok :
            return jsonify ({'ok':False ,'error':'Falha ao gravar avatar no DB'}),500 
        try :
            logging .debug ('returning admin avatar_url=%s db_ok=%s',avatar_url ,db_ok )
        except Exception :
            pass 
        return jsonify ({'ok':True ,'avatar_url':avatar_url })
    return redirect (url_for ('admin_settings_page'))


@app .route ('/avatar/<int:uid>')
def avatar (uid :int ):
    """Serve o avatar do usuário: prioriza o BLOB armazenado no DB, em fallback tenta arquivos estáticos."""
    try :
        blob ,mime =models .get_user_avatar_blob (uid )
        if blob :
            try :
                return send_file (io .BytesIO (blob ),mimetype =(mime or 'application/octet-stream'))
            except Exception :
                return send_file (io .BytesIO (blob ),mimetype =(mime or 'application/octet-stream'))
        user =models .get_user_by_id (uid )
        fn =None 
        try :
            fn =user ['avatar_filename']if 'avatar_filename'in user .keys ()else (user [0 ]if len (user )>0 else None )
        except Exception :
            try :
                fn =user .avatar_filename 
            except Exception :
                fn =None 
        base =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars')
        if fn :
            p =os .path .join (base ,fn )
            if os .path .exists (p ):
                return send_file (p )
        if os .path .isdir (base ):
            for ext in ('png','jpg','jpeg','gif'):
                p =os .path .join (base ,f"{uid }.{ext }")
                if os .path .exists (p ):
                    return send_file (p )
    except Exception :
        pass 
    abort (404 )


@app .route ('/admin/avatar/<int:aid>')
def admin_avatar (aid :int ):
    """Serve o avatar do admin: prioriza BLOB no DB admin, em fallback tenta arquivo estático em uploads/avatars/"""
    try :
        blob ,mime =models .get_admin_avatar_blob (aid )
        if blob :
            try :
                return send_file (io .BytesIO (blob ),mimetype =(mime or 'application/octet-stream'))
            except Exception :
                return send_file (io .BytesIO (blob ),mimetype =(mime or 'application/octet-stream'))
        admin =models .get_admin_by_id (aid )
        fn =None 
        try :
            if admin :
                fn =admin ['avatar_filename']if 'avatar_filename'in admin .keys ()else (admin [0 ]if len (admin )>0 else None )
        except Exception :
            try :
                fn =admin .avatar_filename 
            except Exception :
                fn =None 
        base =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars')
        if fn :
            p =os .path .join (base ,fn )
            if os .path .exists (p ):
                return send_file (p )
        if os .path .isdir (base ):
            for ext in ('png','jpg','jpeg','gif'):
                p =os .path .join (base ,f"{aid }.{ext }")
                if os .path .exists (p ):
                    return send_file (p )
    except Exception :
        pass 
    abort (404 )


@app .route ('/api/avatar_status')
@login_required 
def api_avatar_status ():
    """Retorna o estado atual do avatar do usuário logado: nome no DB e se o arquivo existe."""
    try :

        if session .get ('is_admin'):
            aid =session .get ('admin_id')
            if not aid :
                return jsonify ({'ok':False ,'error':'Sessão admin inválida'}),404 

            try :
                blob ,mime =models .get_admin_avatar_blob (aid )
            except Exception :
                blob ,mime =(None ,None )
            filename =None 
            exists =False 
            url =None 
            if blob :
                try :
                    url =url_for ('admin_avatar',aid =aid )
                    exists =True 
                except Exception :
                    url =None 
            else :
                try :
                    admin =models .get_admin_by_id (aid )
                    try :
                        filename =admin ['avatar_filename']if 'avatar_filename'in admin .keys ()else (admin [0 ]if len (admin )>0 else None )
                    except Exception :
                        filename =None 
                except Exception :
                    filename =None 
                if filename :
                    p =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars',filename )
                    exists =os .path .exists (p )
                    if exists :
                        url =url_for ('static',filename =f'uploads/avatars/{filename }')
            return jsonify ({'ok':True ,'avatar_filename':filename ,'file_exists':bool (exists ),'avatar_url':url })


        row =_get_user_row_from_session ()
        if not row :
            return jsonify ({'ok':False ,'error':'Usuário não encontrado'}),404 
        try :
            filename =row ['avatar_filename']if 'avatar_filename'in row .keys ()else (row [0 ]if len (row )>0 else None )
        except Exception :
            filename =None 
        exists =False 
        url =None 
        if filename :
            p =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars',filename )
            exists =os .path .exists (p )
            if exists :
                url =url_for ('static',filename =f'uploads/avatars/{filename }')
        return jsonify ({'ok':True ,'avatar_filename':filename ,'file_exists':bool (exists ),'avatar_url':url })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/import',methods =['GET','POST'])
def admin_import ():
    key =request .args .get ('key')or request .form .get ('key')
    allowed_salas =get_allowed_salas ()
    if not session .get ('is_admin'):
        if not key :
            return render_template ('admin_import.html',key_required =True ,allowed_salas =allowed_salas )
        admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
        if key not in [v for v in admin_keys .values ()if v ]:
            return render_template ('admin_import.html',error ='Access denied',key_required =True ,allowed_salas =allowed_salas )

    report =None 
    if request .method =='POST':
        force_sala =(request .form .get ('force_sala')or '').strip ()or None 
        if force_sala and force_sala not in allowed_salas :
            return render_template ('admin_import.html',error ='Sala forçada inválida',allowed_salas =allowed_salas ,key_required =False )
        f =request .files .get ('csvfile')
        if not f :
            return render_template ('admin_import.html',error ='No file uploaded',allowed_salas =allowed_salas )
        stream =io .StringIO (f .stream .read ().decode ('utf-8'))
        reader =csv .DictReader (stream )
        successes =[]
        errors =[]
        for i ,row in enumerate (reader ,start =1 ):
            email =(row .get ('email')or '').strip ()
            name =(row .get ('name')or '').strip ()or ''
            sala =(row .get ('sala')or '').strip ()or ''
            if force_sala :
                sala =force_sala 
            password =(row .get ('password')or '').strip ()
            if not email :
                errors .append ((i ,email ,'email missing'))
                continue 
            if not sala or sala not in allowed_salas :
                errors .append ((i ,email ,f'sala inválida: {sala }'))
                continue 
            if not password :
                password =''.join (random .choice (string .ascii_letters +string .digits )for _ in range (10 ))
            try :
                uid =models .create_user (email ,name ,sala ,password )
                successes .append ({'line':i ,'email':email ,'id':uid ,'password':password })
            except Exception as e :
                errors .append ((i ,email ,str (e )))
        output =io .StringIO ()
        writer =csv .DictWriter (output ,fieldnames =['line','email','id','password','error'])
        writer .writeheader ()
        for s in successes :
            writer .writerow ({'line':s ['line'],'email':s .get ('email',''),'id':s ['id'],'password':s ['password'],'error':''})
        for e in errors :
            writer .writerow ({'line':e [0 ],'email':e [1 ],'id':'','password':'','error':e [2 ]})
        output .seek (0 )
        return send_file (io .BytesIO (output .getvalue ().encode ('utf-8')),mimetype ='text/csv',as_attachment =True ,download_name ='import_report.csv')
    return render_template ('admin_import.html',allowed_salas =allowed_salas ,key_required =False )


@app .route ('/admin/contents',methods =['GET','POST'])
@admin_required 
def admin_contents ():
    key =request .args .get ('key')or request .form .get ('key')
    allowed_salas =get_allowed_salas ()
    allowed_kinds =['atividades','trabalhos','divulgacao','eventos','reunioes','aula']
    if not session .get ('is_admin'):
        if not key :
            return render_template ('admin_import.html',key_required =True ,allowed_salas =allowed_salas )
        admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
        if key not in [v for v in admin_keys .values ()if v ]:
            return render_template ('admin_import.html',error ='Access denied',key_required =True ,allowed_salas =allowed_salas )

    if request .method =='POST':
        sala =request .form .get ('sala')or ''
        kind =request .form .get ('kind')or request .form .get ('category')or ''
        title =request .form .get ('title')or ''
        body =request .form .get ('body')or ''
        title =sanitize_html (title )
        body =sanitize_html (body )
        if sala not in allowed_salas :
            return render_template ('admin_import.html',error ='Sala inválida',allowed_salas =allowed_salas )
        if kind not in allowed_kinds :
            return render_template ('admin_import.html',error ='Kind inválido',allowed_salas =allowed_salas )

        try :
            _require_kind_permission_or_403 (kind )
        except Exception :
            return render_template ('admin_import.html',error ='Permissão negada',allowed_salas =allowed_salas )
        models .create_content (sala ,kind ,title ,body )
        flash ('Conteúdo criado com sucesso')
        return redirect (url_for ('admin_contents',key =key ))

    sala =request .args .get ('sala')or ''
    kind =request .args .get ('kind')or ''
    contents =[]
    if sala :
        contents =models .get_contents_for_sala (sala ,kind if kind else None )
    return render_template ('admin_contents.html',allowed_salas =allowed_salas ,contents =contents ,sala =sala ,kind =kind ,key =key ,allowed_kinds =allowed_kinds )


@app .route ('/admin/content/<int:cid>/edit',methods =['GET','POST'])
@admin_required 
def admin_content_edit (cid ):
    key =request .args .get ('key')or request .form .get ('key')
    allowed_salas =get_allowed_salas ()
    allowed_kinds =['atividades','trabalhos','divulgacao','eventos','reunioes','aula']
    if not session .get ('is_admin'):
        if not key :
            return render_template ('admin_import.html',key_required =True ,allowed_salas =allowed_salas )
        admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
        if key not in [v for v in admin_keys .values ()if v ]:
            return render_template ('admin_import.html',key_required =True ,allowed_salas =allowed_salas )

    item =models .get_content_by_id (cid )
    if not item :
        abort (404 )


    try :
        item_kind =item ['kind']if 'kind'in item .keys ()else (item [2 ]if len (item )>2 else None )
    except Exception :
        try :
            item_kind =item [2 ]
        except Exception :
            item_kind =None 
    try :
        _require_kind_permission_or_403 (item_kind )
    except Exception :
        abort (403 )

    if request .method =='POST':
        sala =request .form .get ('sala')or ''
        kind =request .form .get ('kind')or ''
        title =request .form .get ('title')or ''
        body =request .form .get ('body')or ''
        title =sanitize_html (title )
        body =sanitize_html (body )
        if sala not in allowed_salas :
            flash ('Sala inválida')
            return redirect (url_for ('admin_content_edit',cid =cid ,key =key ))
        if kind not in allowed_kinds :
            flash ('Kind inválido')
            return redirect (url_for ('admin_content_edit',cid =cid ,key =key ))
        models .update_content (cid ,sala ,kind ,title ,body )
        flash ('Conteúdo atualizado')
        return redirect (url_for ('admin_contents',key =key ,sala =sala ))

    return render_template ('admin_content_edit.html',item =item ,allowed_salas =allowed_salas ,allowed_kinds =allowed_kinds ,key =key )


@app .route ('/admin/content/<int:cid>/delete',methods =['POST'])
@admin_required 
def admin_content_delete (cid ):
    key =request .form .get ('key')or request .args .get ('key')
    if not session .get ('is_admin'):
        if not key :
            abort (403 )
        admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
        if key not in [v for v in admin_keys .values ()if v ]:
            abort (403 )

    try :
        item =models .get_content_by_id (cid )
        if item :
            try :
                item_kind =item ['kind']if 'kind'in item .keys ()else (item [2 ]if len (item )>2 else None )
            except Exception :
                try :
                    item_kind =item [2 ]
                except Exception :
                    item_kind =None 
            try :
                _require_kind_permission_or_403 (item_kind )
            except Exception :
                abort (403 )
    except Exception :
        pass 
    models .delete_content (cid )
    is_ajax =request .headers .get ('X-Requested-With')=='XMLHttpRequest'
    if is_ajax :
        return jsonify ({'ok':True ,'message':'Conteúdo removido com sucesso'})
    flash ('Conteúdo removido')
    return redirect (url_for ('admin_contents',key =key ))


@app .route ('/admin/login',methods =['GET','POST'])
def admin_login ():
    """Login de administrador por email + senha.

    Requer também a `ADMIN_KEY` fornecida no formulário (campo `admin_key`).
    """
    error =None 
    next_url =request .args .get ('next')or request .form .get ('next')or url_for ('adm_dashboard')



    if request .method =='POST':
        email =(request .form .get ('email')or '').strip ().lower ()
        password =(request .form .get ('password')or '')
        try :
            admin =models .verify_admin_email (email ,password )
            if admin :
                try :
                    admin_name =admin ['name']if 'name'in admin .keys ()else (admin [2 ]if len (admin )>2 else email )
                except Exception :
                    admin_name =email 


                session .clear ()
                session ['is_admin']=True 
                session ['admin_id']=admin ['id']if 'id'in admin .keys ()else admin [0 ]
                session ['admin_name']=admin_name 

                try :
                    session ['admin_email']=email 
                except Exception :
                    pass 
                try :

                    session ['admin_cargo']=admin ['cargo']if 'cargo'in admin .keys ()else (admin [3 ]if len (admin )>3 else None )
                except Exception :
                    pass 
                try :
                    session ['last_activity']=int (time .time ())
                except Exception :
                    pass 
                flash ('Login admin efetuado (conta: {})'.format (admin_name ),'admin')
                app .logger .info ('Admin login successful: %s',email )
                return redirect (next_url )
            else :
                error ='Credenciais inválidas'
        except Exception :
            app .logger .exception ('Erro no login admin')
            error ='Erro ao processar login admin'

    return render_template ('admin_login.html',error =error ,next =next_url )


@app .route ('/admin/signup',methods =['GET','POST'])
def admin_signup ():
    """Criação de conta administrativa. Requer `ADMIN_KEY` no formulário para autorizar criação."""
    error =None 
    field_errors ={}
    email =''
    name =''
    cargo ='moderador'

    admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
    if not any ([v for v in admin_keys .values ()if v ]):
        return render_template ('admin_signup.html',error ='Chaves administrativas não configuradas no servidor')

    if request .method =='POST':
        email =(request .form .get ('email')or '').strip ().lower ()
        name =(request .form .get ('name')or '').strip ()or ''
        password =(request .form .get ('password')or '')
        password2 =(request .form .get ('password2')or '')
        cargo =(request .form .get ('cargo')or 'moderador').strip ().lower ()
        admin_key =(request .form .get ('admin_key')or '').strip ()

        def _is_printable_ascii (value ):
            try :
                return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
            except Exception :
                return False 

        if email and not _is_printable_ascii (email ):
            field_errors ['email']='Caracteres não permitidos estão sendo utilizados'
        if name and not _is_printable_ascii (name ):
            field_errors ['name']='Caracteres não permitidos estão sendo utilizados'
        if cargo and not _is_printable_ascii (cargo ):
            field_errors ['cargo']='Caracteres não permitidos estão sendo utilizados'

        if not email :
            field_errors ['email']='Email é obrigatório'
        if not admin_key :
            field_errors ['admin_key']='Chave administrativa é obrigatória'
        else :
            expected =admin_keys .get (cargo )if isinstance (admin_keys ,dict )else None 


            if not expected or admin_key !=expected :
                field_errors ['admin_key']='Chave administrativa inválida para o cargo selecionado'

        if not password or len (password )<8 :
            field_errors ['password']='Senha muito curta (mín. 8)'
        if password !=password2 :
            field_errors ['password2']='As senhas não coincidem'

        allowed_cargos =('professor','coordenacao','moderador')
        if cargo not in allowed_cargos :
            field_errors ['cargo']='Cargo inválido'

        if not field_errors :
            try :
                models .init_db ()

                uid =models .create_admin (email ,name ,password ,cargo )


                session .clear ()
                session ['is_admin']=True 
                session ['admin_id']=uid 
                session ['admin_name']=name or email 

                try :
                    session ['admin_email']=email 
                except Exception :
                    pass 
                try :
                    session ['admin_cargo']=cargo 
                except Exception :
                    pass 
                try :
                    session ['last_activity']=int (time .time ())
                except Exception :
                    pass 
                flash ('Conta administrativa criada e logada','admin')
                return redirect (url_for ('adm_dashboard'))
            except sqlite3 .IntegrityError :
                field_errors ['email']='Este e-mail já está cadastrado como admin.'
                error ='E-mail já cadastrado'
            except Exception as e :
                app .logger .exception ('Erro ao criar admin')
                error ='Erro ao criar conta admin'

    return render_template ('admin_signup.html',error =error ,email =email ,name =name ,cargo =cargo ,field_errors =field_errors )


@app .route ('/ADM',methods =['GET','POST'])
@admin_required 
def adm_dashboard ():
    """Painel administrativo acessível em /ADM. Funciona por sessão (session['is_admin']) sem exigir chave.
    Permite criar conteúdos e listar por sala/kind (mesma template usada por /admin/contents).
    """
    allowed_salas =get_allowed_salas ()
    allowed_kinds =['atividades','trabalhos','divulgacao','eventos','reunioes','aula']

    if request .method =='POST':
        sala =request .form .get ('sala')or ''
        kind =request .form .get ('kind')or request .form .get ('category')or ''
        subkind =request .form .get ('subkind')or None 
        destino =request .form .get ('destino')or None 
        categoria =request .form .get ('categoria')or None 
        tipo =request .form .get ('tipo')or None 
        title =sanitize_html (request .form .get ('title')or '')
        body =sanitize_html (request .form .get ('body')or '')
        author =sanitize_html (request .form .get ('author')or '')
        start_date =(request .form .get ('start_date')or '').strip ()or None 
        due_date =(request .form .get ('due_date')or '').strip ()or None 

        if sala not in allowed_salas :
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':False ,'error':'Sala inválida'}),400 
            flash ('Sala inválida')
            return redirect (url_for ('adm_dashboard'))

        try :
            if isinstance (kind ,str )and kind .startswith ('reunioes'):
                kind ='reunioes'
        except Exception :
            pass 

        if kind not in allowed_kinds :
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':False ,'error':'Kind inválido'}),400 
            flash ('Kind inválido')
            return redirect (url_for ('adm_dashboard'))

        try :
            final_subkind =subkind 
            if kind =='divulgacao'and destino :
                final_subkind =destino 
            elif kind =='eventos'and categoria :
                final_subkind =categoria 
            elif kind =='reunioes'and tipo :
                final_subkind =tipo 

            models .create_content (sala ,kind ,title ,body ,author =author or None ,start_date =start_date ,due_date =due_date ,subkind =final_subkind )
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':True ,'message':'Conteúdo criado com sucesso','kind':kind })
            flash ('Conteúdo criado com sucesso')
        except Exception as e :
            if request .headers .get ('X-Requested-With')=='XMLHttpRequest':
                return jsonify ({'ok':False ,'error':str (e )}),500 
            flash ('Erro ao criar conteúdo: '+str (e ))
        return redirect (url_for ('adm_dashboard'))


    user =SimpleNamespace (
    name =(session .get ('admin_name')or 'ADM'),
    sala =None ,
    email =(session .get ('admin_email')if session .get ('admin_email')else None ),
    avatar_filename =None 
    )
    try :
        avatar_url =url_for ('admin_avatar',aid =session .get ('admin_id'))if session .get ('admin_id')else None 
    except Exception :
        avatar_url =None 
    return render_template ('index.html',user =user ,avatar_url =avatar_url )


@app .route ('/ADM-fragment')
@admin_required 
def adm_dashboard_fragment ():
    """Fragment endpoint para /ADM: retorna apenas conteúdo (sem app-shell)
    Usado para carregamento AJAX após delete de conteúdo.
    """
    user =SimpleNamespace (
    name =(session .get ('admin_name')or 'ADM'),
    sala =None ,
    email =(session .get ('admin_email')if session .get ('admin_email')else None ),
    avatar_filename =None 
    )
    return render_template ('inicio_conteudo.html',user =user ,sala =None ,contents =[])



@app .route ('/api/adicionar/atividades',methods =['POST'])
@admin_required 
def api_adicionar_atividades ():
    """API para adicionar conteúdo exclusivamente na página de Atividades."""
    try :
        _require_kind_permission_or_403 ('atividades')
        success ,message ,content_id =content_handlers .handle_add_atividades (request .form )
        if success :
            kind_type =request .form .get ('kind','atividades').strip ()
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':kind_type })
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/adicionar/provas',methods =['POST'])
@admin_required 
def api_adicionar_provas ():
    """API para adicionar Provas (salvas como kind='provas')."""
    try :
        _require_kind_permission_or_403 ('provas')
        success ,message ,content_id =content_handlers .handle_add_provas (request .form )
        if success :
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':'provas'})
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/adicionar/aula',methods =['POST'])
@admin_required 
def api_adicionar_aula ():
    """API para adicionar conteúdo exclusivamente na página de Aula."""
    try :
        _require_kind_permission_or_403 ('aula')
        success ,message ,content_id ,destino =content_handlers .handle_add_aula (request .form )
        if success :
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':'aula','destino':destino })
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/adicionar/reunioes',methods =['POST'])
@admin_required 
def api_adicionar_reunioes ():
    """API para adicionar conteúdo exclusivamente na página de Reuniões."""
    try :
        _require_kind_permission_or_403 ('reunioes')
        success ,message ,content_id =content_handlers .handle_add_reunioes (request .form )
        if success :
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':'reunioes'})
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/adicionar/eventos',methods =['POST'])
@admin_required 
def api_adicionar_eventos ():
    """API para adicionar conteúdo exclusivamente na página de Eventos."""
    try :
        _require_kind_permission_or_403 ('eventos')
        success ,message ,content_id =content_handlers .handle_add_eventos (request .form )
        if success :
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':'eventos'})
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/adicionar/divulgacao',methods =['POST'])
@admin_required 
def api_adicionar_divulgacao ():
    """API para adicionar conteúdo exclusivamente na página de Divulgação."""
    try :
        _require_kind_permission_or_403 ('divulgacao')
        success ,message ,content_id =content_handlers .handle_add_divulgacao (request .form )
        if success :
            return jsonify ({'ok':True ,'message':message ,'content_id':content_id ,'kind':'divulgacao'})
        else :
            return jsonify ({'ok':False ,'error':message }),400 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/conteudo/<int:content_id>/editar',methods =['GET'])
@login_required 
@admin_required 
def editar_conteudo (content_id ):
    """Página de edição de conteúdo."""
    try :
        content =models .get_content_by_id (content_id )
        if not content :
            flash ('Conteúdo não encontrado','error')
            return redirect (url_for ('conteudo_atividades'))

        if hasattr (content ,'keys'):
            content_dict =dict (zip (content .keys (),content ))
        else :
            content_dict =content 

        kind =content_dict .get ('kind','atividades')
        template_name =f'edit_content_{kind }.html'

        try :
            return render_template (template_name ,content =content_dict )
        except :
            return render_template ('edit_content_page.html',content =content_dict )
    except Exception as e :
        flash (f'Erro ao carregar conteúdo: {str (e )}','error')
        return redirect (url_for ('conteudo_atividades'))


@app .route ('/api/conteudo/<int:content_id>',methods =['GET'])
@login_required 
@admin_required 
def api_get_conteudo (content_id ):
    """Retorna dados de um conteúdo em JSON."""
    try :
        content =models .get_content_by_id (content_id )
        if not content :
            return jsonify ({'ok':False ,'error':'Conteúdo não encontrado'}),404 

        if hasattr (content ,'keys'):
            content_dict =dict (zip (content .keys (),content ))
        else :
            content_dict =content 

        return jsonify ({'ok':True ,'content':content_dict })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/modal/editar/<int:content_id>',methods =['GET'])
@login_required 
@admin_required 
def get_edit_modal (content_id ):
    """Retorna apenas o HTML do modal de edição para o tipo específico de conteúdo."""
    try :
        content =models .get_content_by_id (content_id )
        if not content :
            return jsonify ({'ok':False ,'error':'Conteúdo não encontrado'}),404 

        if hasattr (content ,'keys'):
            content_dict =dict (zip (content .keys (),content ))
        else :
            content_dict =content 

        kind =content_dict .get ('kind','atividades')
        template_name =f'_edit_modal_{kind }.html'

        try :
            html =render_template (template_name ,content =content_dict )
        except :
            html =render_template ('_edit_modal_atividades.html',content =content_dict )

        return html 
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/editar/<kind>',methods =['POST'])
@admin_required 
def api_editar_conteudo (kind ):
    """API genérica para editar conteúdo de qualquer tipo."""
    try :
        content_id =request .form .get ('content_id')
        if not content_id :
            return jsonify ({'ok':False ,'error':'ID do conteúdo não fornecido'}),400 

        content =models .get_content_by_id (content_id )
        if not content :
            return jsonify ({'ok':False ,'error':'Conteúdo não encontrado'}),404 

        models .update_content_fields (
        content_id ,
        title =request .form .get ('title'),
        body =request .form .get ('body'),
        author =request .form .get ('author'),
        start_date =request .form .get ('start_date'),
        due_date =request .form .get ('due_date'),
        materia =request .form .get ('materia')
        )

        if kind =='provas':
            qjson =request .form .get ('questions_json')or None 
            if qjson is not None :

                try :
                    import json as _json 
                    parsed =_json .loads (qjson )

                    models .update_content_questions (content_id ,_json .dumps (parsed ))
                except Exception as e :
                    return jsonify ({'ok':False ,'error':'JSON de questões inválido: '+str (e )}),400 

        return jsonify ({
        'ok':True ,
        'message':'Conteúdo atualizado com sucesso',
        'content_id':content_id 
        })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/api/schedule/aula',methods =['GET','POST'])
def api_schedule_aula ():
    """GET: retorna a última planilha salva para a sala (admin pode passar ?sala=)
       POST: salva a planilha (apenas admin) - corpo JSON { sala: '1°A', data: {...} }
    """
    try :
        if request .method =='GET':
            sala =request .args .get ('sala')or None 
            if not sala and not session .get ('is_admin'):
                row =_get_user_row_from_session ()
                sala =row ['sala']if row else None 
            if not sala :
                return jsonify ({'ok':False ,'error':'Sala não informada'}),400 
            rec =models .get_schedule (sala )
            if rec :
                try :
                    data =json .loads (rec ['data'])
                except Exception :
                    data ={}
                return jsonify ({'ok':True ,'data':data ,'created_at':rec ['created_at']})
            return jsonify ({'ok':True ,'data':{}})

        if request .method =='POST':
            if not session .get ('is_admin'):
                return jsonify ({'ok':False ,'error':'Ação restrita a administradores'}),403 
            payload =request .get_json ()or {}
            sala =payload .get ('sala')or None 
            data_obj =payload .get ('data')or None 
            if not sala or data_obj is None :
                return jsonify ({'ok':False ,'error':'Parâmetros inválidos'}),400 
            data_json =json .dumps (data_obj )
            created_by =session .get ('admin_name')or 'admin'
            sid =models .create_schedule (sala ,data_json ,created_by )

            try :
                slots_list =[]
                for key ,value in data_obj .items ():
                    if key .startswith ('slot_')and value :
                        parts =key .split ('_')
                        if len (parts )>=4 :
                            dia =parts [1 ]
                            periodo =int (parts [2 ])
                            field_type ='_'.join (parts [3 :])

                            slot_key =f"{dia }_{periodo }"
                            existing_slot =next ((s for s in slots_list if s ['key']==slot_key ),None )
                            if not existing_slot :
                                existing_slot ={'key':slot_key ,'periodo':periodo ,'dia':dia ,'horario':None ,'disciplina':None }
                                slots_list .append (existing_slot )

                            if field_type =='time':
                                existing_slot ['horario']=value 
                            elif field_type =='class':
                                existing_slot ['disciplina']=value 

                for slot in slots_list :
                    del slot ['key']

                models .bulk_insert_schedule_slots (sala ,slots_list )
            except Exception as e :
                print (f'Erro ao salvar schedule_slots: {e }')

            return jsonify ({'ok':True ,'schedule_id':sid })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/logout')
def admin_logout ():
    session .pop ('is_admin',None )
    session .pop ('user_id',None )
    session .pop ('admin_name',None )
    flash ('Logout admin realizado')
    return redirect (url_for ('index'))


@app .route ('/conteudo/divulgacao')
@login_required 
def conteudo_divulgacao ():
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    tipo =request .args .get ('tipo')or None 
    contents =[]

    try :
        if tipo and tipo :
            if session .get ('is_admin')and not sala :
                all_contents =models .get_contents ('divulgacao')
            else :
                all_contents =models .get_contents_for_sala (sala ,'divulgacao')if sala else []

            def get_subkind (c ):
                try :
                    if isinstance (c ,dict ):
                        return c .get ('subkind')
                    return c [10 ]if len (c )>10 else None 
                except :
                    return None 

            t =tipo .strip ().lower ()
            if t in ('externo','escola'):
                contents =[c for c in all_contents if not get_subkind (c )or (get_subkind (c )or '').lower ()in ('escola','externo')]
                return render_template ('divulgacao_para_escola.html',sala =sala ,contents =contents ,is_partial =True )
            elif t in ('turma',):
                contents =[c for c in all_contents if (get_subkind (c )or '').lower ()=='turma']
                return render_template ('divulgacao_para_turma.html',sala =sala ,contents =contents ,is_partial =True )
    except Exception :
        pass 

    return render_template ('divulgacao_conteudo.html',sala =sala )

@app .route ('/divulgacao')
def divulgacao ():
    return render_template ('divulgacao.html')

@app .route ('/conteudo/eventos')
@login_required 
def conteudo_eventos ():
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    categoria =request .args .get ('categoria')or None 
    tipo =request .args .get ('tipo')or None 
    contents =[]

    def get_subkind (c ):
        try :
            if isinstance (c ,dict ):
                return c .get ('subkind')
            return c [10 ]if len (c )>10 else None 
        except :
            return None 

    try :
        if tipo and tipo .strip ().lower ()in ('escola','turma'):
            t =tipo .strip ().lower ()
            if session .get ('is_admin')and not sala :
                contents =models .get_contents ('eventos')
            else :
                contents =models .get_contents_for_sala (sala ,'eventos')if sala else []
            return render_template ('eventos_conteudo.html',sala =sala ,contents =contents ,tipo =t ,is_partial =True )

        if categoria :
            cat =categoria .strip ().lower ()
            if session .get ('is_admin')and not sala :
                all_contents =models .get_contents ('eventos')
            else :
                all_contents =models .get_contents_for_sala (sala ,'eventos')if sala else []

            if cat =='feiras'or cat =='feira':
                contents =[c for c in all_contents if (get_subkind (c )or '').lower ()in ('feiras','feira')]
                return render_template ('eventos_categoria_feiras.html',sala =sala ,contents =contents ,is_partial =True )
            if cat =='competições'or cat =='competicoes':
                contents =[c for c in all_contents if (get_subkind (c )or '').lower ()in ('competicoes','competições')]
                return render_template ('eventos_categoria_competicoes.html',sala =sala ,contents =contents ,is_partial =True )
            if cat =='outros':
                contents =[c for c in all_contents if (get_subkind (c )or '').lower ()=='outros']
                return render_template ('eventos_categoria_outros.html',sala =sala ,contents =contents ,is_partial =True )
    except Exception :
        pass 

    return render_template ('eventos_conteudo.html',sala =sala )

@app .route ('/eventos')
def eventos ():
    return render_template ('eventos.html')

@app .route ('/conteudo/reunioes')
@login_required 
def conteudo_reunioes ():
    user =_get_user_row_from_session ()
    sala =user ['sala']if user else None 
    tipo =request .args .get ('tipo')or None 
    contents =[]

    if (sala or session .get ('is_admin'))and tipo :
        try :
            if session .get ('is_admin')and not sala :
                all_contents =models .get_contents ('reunioes')
            else :
                all_contents =models .get_contents_for_sala (sala ,'reunioes')

            def get_subkind (c ):
                try :
                    if isinstance (c ,dict ):
                        return c .get ('subkind')
                    return c [10 ]if len (c )>10 else None 
                except :
                    return None 

            t =tipo .strip ().lower ()
            if t =='turma':
                contents =[c for c in all_contents if not get_subkind (c )or (get_subkind (c )or '').lower ()=='turma']
            elif t =='coordenacao'or t =='coordenação':
                contents =[c for c in all_contents if (get_subkind (c )or '').lower ()in ('coordenacao','coordenação')]
            else :
                contents =all_contents 
        except Exception :
            contents =[]
        t =tipo .strip ().lower ()
        if t =='turma':
            return render_template ('reunioes_turma_fragment.html',sala =sala ,contents =contents ,is_partial =True )
        if t =='coordenacao'or t =='coordenação':
            return render_template ('reunioes_coordenacao_fragment.html',sala =sala ,contents =contents ,is_partial =True )
        return render_template ('reunioes_tipo_conteudo.html',sala =sala ,tipo =tipo ,contents =contents ,is_partial =True )

    if sala or session .get ('is_admin'):
        try :
            if session .get ('is_admin')and not sala :
                contents =models .get_contents ('reunioes')
            else :
                contents =models .get_contents_for_sala (sala ,'reunioes')
        except Exception :
            contents =[]

    return render_template ('reunioes_conteudo.html',sala =sala ,contents =contents )

@app .route ('/reunioes')
def reunioes ():
    user =None 
    row =_get_user_row_from_session ()
    sala =None 
    contents =[]

    if session .get ('is_admin'):
        contents =models .get_contents ('reunioes')
    elif row :
        try :
            user =SimpleNamespace (**dict (row ))
        except Exception :
            user =row 
        sala =user .sala if user and hasattr (user ,'sala')else None 
        tipo =request .args .get ('tipo')or None 
        if sala and tipo :
            try :
                contents =models .get_contents_for_sala (sala ,'reunioes')
            except Exception :
                contents =[]

    tipo =request .args .get ('tipo')or None 
    if tipo :
        return render_template ('reunioes_page.html',user =user ,sala =sala ,tipo =tipo ,contents =contents )
    return render_template ('reunioes.html',user =user ,sala =sala ,tipo =tipo ,contents =contents )


@app .route ('/conteudo/<int:cid>/detalhes')
@login_required 
def conteudo_detalhes (cid ):
    """Página de detalhes completos de um conteúdo específico.
    Mostra título, especificações, datas, autor e outras informações.
    O template renderizado depende do tipo (kind) do conteúdo.
    Query params opcionais:
    - destino: para divulgacao (escola/turma)
    - tipo: para reunioes (turma/coordenacao) ou escopo geral
    - categoria: para eventos (feiras/competicoes/outros)
    """
    try :
        item =models .get_content_by_id (cid )
        if not item :
            abort (404 )

        try :
            item_dict =dict (item )if hasattr (item ,'keys')else item 
        except Exception :
            item_dict =item 

        try :
            kind =item_dict .get ('kind')if isinstance (item_dict ,dict )else item ['kind']
        except Exception :
            kind ='atividades'

        destino =request .args .get ('destino')or None 
        tipo =request .args .get ('tipo')or None 
        categoria =request .args .get ('categoria')or None 

        template_map ={
        'atividades':'conteudo_detalhes_atividades.html',
        'trabalhos':'conteudo_detalhes_trabalhos.html',
        'divulgacao':'conteudo_detalhes_divulgacao.html',
        'eventos':'conteudo_detalhes_eventos.html',
        'reunioes':'conteudo_detalhes_reunioes.html',
        'aula':'conteudo_detalhes_aula.html',
        'provas':'conteudo_detalhes_provas.html',
        }

        template_name =template_map .get (kind ,'conteudo_detalhes_atividades.html')




        if kind =='provas':
            try :
                qraw =item_dict .get ('questions')if isinstance (item_dict ,dict )else None 
                if qraw and isinstance (qraw ,str ):
                    try :
                        parsed =json .loads (qraw )

                        def normalize_questions (qs ):
                            import re 
                            out =[]
                            img_src_re =re .compile (r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>',re .I )
                            figure_re =re .compile (r'<figure[\s\S]*?>[\s\S]*?<\/figure>',re .I )
                            figcap_re =re .compile (r'<figcaption[^>]*>([\s\S]*?)<\/figcaption>',re .I )
                            for q in (qs or []):
                                try :
                                    if not isinstance (q ,dict ):
                                        out .append (q );continue 
                                    text =q .get ('text')or ''
                                    media =q .get ('media')or ''


                                    srcs_in_text =set (img_src_re .findall (text ))
                                    srcs_in_media =set (img_src_re .findall (media ))


                                    if srcs_in_media and text :
                                        for src in srcs_in_media :
                                            text =re .sub (r'<img[^>]+src=["\']'+re .escape (src )+r'["\'][^>]*>','',text ,flags =re .I )
                                            text =re .sub (r'<figure[\s\S]*?>[\s\S]*?<img[^>]+src=["\']'+re .escape (src )+r'["\'][\s\S]*?<\/figure>','',text ,flags =re .I )


                                    captions =[]
                                    for cap in figcap_re .findall (media or ''):
                                        c =cap .strip ()
                                        if c :captions .append (c )
                                    for cap in figcap_re .findall (text or ''):
                                        c =cap .strip ()
                                        if c and c not in captions :captions .append (c )


                                    unique_srcs =[]
                                    new_media_parts =[]
                                    for m in figure_re .findall (media ):
                                        s =img_src_re .findall (m )
                                        key =s [0 ]if s else m 
                                        if key not in unique_srcs :

                                            capm =figcap_re .search (m )
                                            if capm :
                                                captxt =capm .group (1 ).strip ()
                                                if captxt and captxt not in captions :
                                                    captions .append (captxt )

                                            clean_m =figcap_re .sub ('',m )
                                            unique_srcs .append (key );new_media_parts .append (clean_m )


                                    imgs =img_src_re .findall (media )
                                    if imgs and not new_media_parts :
                                        seen =set ()
                                        parts =[]
                                        for src in imgs :
                                            if src in seen :continue 
                                            seen .add (src )
                                            parts .append (f'<img src="{src }">')
                                        new_media ='\n'.join (parts )
                                    else :
                                        new_media ='\n'.join (new_media_parts )


                                    enun =q .get ('enunciado')
                                    if (not enun or str (enun ).strip ()=='')and text :

                                        text_no_figcap =figcap_re .sub ('',text )
                                        enun =re .sub (r'<[^>]+>','',text_no_figcap ).strip ()


                                    if (not new_media )and text :
                                        figs =figure_re .findall (text )
                                        if figs :
                                            moved_parts =[]
                                            for ftag in figs :

                                                capm =figcap_re .search (ftag )
                                                if capm :
                                                    captxt =capm .group (1 ).strip ()
                                                    if captxt and captxt not in captions :
                                                        captions .append (captxt )
                                                clean_f =figcap_re .sub ('',ftag )
                                                moved_parts .append (clean_f )
                                                text =text .replace (ftag ,'')
                                            new_media ='\n'.join (moved_parts )


                                    def strip_caption_text (s ,caps ):
                                        out_s =s 
                                        for c in caps :
                                            if not c :continue 

                                            out_s =out_s .replace (c ,'')

                                            out_s =re .sub (r'(Fonte[:\-\s]*?)'+re .escape (c ),'',out_s ,flags =re .I )
                                        return out_s 

                                    if enun :
                                        enun =strip_caption_text (enun ,captions ).strip ()


                                    if captions and not q .get ('source'):
                                        q ['source']=captions [0 ]


                                    q ['text']=(text .strip ()if text else '')
                                    if enun :q ['enunciado']=enun 
                                    if new_media :
                                        q ['media']=new_media 
                                    else :
                                        q .pop ('media',None )
                                    out .append (q )
                                except Exception :
                                    out .append (q )
                            return out 

                        item_dict ['questions_list']=normalize_questions (parsed )
                    except Exception as e :
                        print (f'[conteudo_detalhes] Erro ao fazer parse JSON de questões: {e }')
                        item_dict ['questions_list']=[]
                elif qraw and isinstance (qraw ,(list ,tuple )):
                    item_dict ['questions_list']=list (qraw )
                else :
                    item_dict ['questions_list']=[]
            except Exception as e :
                print (f'[conteudo_detalhes] Erro ao processar questões: {e }')
                item_dict ['questions_list']=[]


        try :
            review_account =request .args .get ('review_account')or request .args .get ('account_id')or request .args .get ('account')
            if review_account and kind =='provas':
                try :
                    acc_id =int (review_account )
                    sub =models .get_prova_submission (cid ,acc_id )
                    if sub :
                        import json as _json 
                        try :
                            answers =_json .loads (sub ['answers'])if sub ['answers']else []
                        except Exception :
                            answers =sub ['answers']
                        amap ={}

                        try :
                            if isinstance (answers ,list ):
                                for a in answers :
                                    if isinstance (a ,dict )and 'qname'in a :
                                        amap [a .get ('qname')]=a .get ('value')
                                    elif isinstance (a ,dict ):

                                        for k ,v in a .items ():
                                            amap [k ]=v 
                            elif isinstance (answers ,dict ):
                                for k ,v in answers .items ():
                                    amap [k ]=v 
                        except Exception :
                            pass 
                        qlist =item_dict .get ('questions_list')or []
                        for idx ,q in enumerate (qlist ):
                            key =f"q_{idx }"
                            if key in amap :
                                try :
                                    q ['answer']=amap .get (key )
                                except Exception :
                                    try :
                                        q ['answer']=str (amap .get (key ))
                                    except Exception :
                                        q ['answer']=None 

                            try :

                                awarded =None 

                                if isinstance (answers ,list ):
                                    for a in answers :
                                        if isinstance (a ,dict )and (a .get ('qname')==key or a .get ('qname')==str (idx )or a .get ('qname')==('q_'+str (idx ))):
                                            if 'points_awarded'in a :
                                                awarded =a .get ('points_awarded')
                                            elif 'points'in a :
                                                awarded =a .get ('points')
                                            break 
                                elif isinstance (answers ,dict ):

                                    if key in answers :
                                        val =answers .get (key )
                                        if isinstance (val ,dict )and 'points_awarded'in val :
                                            awarded =val .get ('points_awarded')
                                        elif isinstance (val ,dict )and 'points'in val :
                                            awarded =val .get ('points')

                                    if awarded is None and str (idx )in answers :
                                        itm =answers .get (str (idx ))
                                        if isinstance (itm ,dict )and 'points_awarded'in itm :
                                            awarded =itm .get ('points_awarded')
                                if awarded is not None :
                                    try :
                                        q ['awarded_points']=float (awarded )
                                    except Exception :
                                        try :
                                            q ['awarded_points']=float (str (awarded ))
                                        except Exception :
                                            q ['awarded_points']=None 
                            except Exception :
                                pass 

                        try :
                            item_dict ['review_submission']={'account_id':acc_id ,'score':sub .get ('score'),'submitted_at':sub .get ('submitted_at')}
                        except Exception :
                            item_dict ['review_submission']={'account_id':acc_id }


                        try :
                            user_row =models .get_user_by_id (acc_id )
                            if user_row :
                                try :

                                    name =user_row ['name']if 'name'in user_row .keys ()else None 
                                    sala_val =user_row ['sala']if 'sala'in user_row .keys ()else None 
                                    email =user_row ['email']if 'email'in user_row .keys ()else None 
                                    item_dict ['review_account']={'id':acc_id ,'name':name ,'sala':sala_val ,'email':email }
                                except Exception :
                                    try :
                                        ur =dict (user_row )
                                        item_dict ['review_account']={'id':acc_id ,'name':ur .get ('name'),'sala':ur .get ('sala'),'email':ur .get ('email')}
                                    except Exception :
                                        item_dict ['review_account']={'id':acc_id }
                            else :
                                item_dict ['review_account']={'id':acc_id }
                        except Exception :
                            item_dict ['review_account']={'id':acc_id }
                except Exception as e :
                    print ('conteudo_detalhes: erro ao carregar revisão da conta',e )
        except Exception :
            pass 

        return render_template (template_name ,item =item_dict ,destino =destino ,tipo =tipo ,categoria =categoria )
    except Exception as e :
        print (f'[conteudo_detalhes] Erro ao carregar conteúdo {cid }: {e }')
        import traceback 
        traceback .print_exc ()
        abort (500 )


@app .route ('/admin/avatars')
def admin_avatars ():
    """Rota administrativa simples (protegida por chave) que retorna JSON com usuários e se o avatar existe no disco.
    Use ?key=ADMIN_KEY para acessar.
    """
    key =request .args .get ('key')or request .form .get ('key')
    admin_keys =app .config .get ('ADMIN_KEYS',{})or {}
    if not key or key not in [v for v in admin_keys .values ()if v ]:
        return jsonify ({'ok':False ,'error':'Chave inválida'}),403 
    try :
        users =models .list_users_summary ()
        base =os .path .join (os .path .dirname (__file__ ),'static','uploads','avatars')
        out =[]
        for u in users :
            fn =u .get ('avatar_filename')
            exists =False 
            if fn :
                p =os .path .join (base ,fn )
                exists =os .path .exists (p )
            out .append ({'id':u .get ('id'),'email':u .get ('email'),'avatar_filename':fn ,'file_exists':bool (exists )})
        return jsonify ({'ok':True ,'users':out })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/salas',methods =['GET'])
@admin_required 
def admin_salas_list ():
    """Retorna JSON com a lista de salas cadastradas."""
    try :
        salas =models .list_salas ()
        return jsonify ({'ok':True ,'salas':salas })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/salas',methods =['POST'])
@admin_required 
def admin_salas_create ():

    try :
        _require_moderador_or_403 ()
    except Exception :
        return jsonify ({'ok':False ,'error':'Permissão negada'}),403 
    name =(request .form .get ('name')or '').strip ()
    if not name :
        return jsonify ({'ok':False ,'error':'nome inválido'}),400 
    try :
        sid =models .add_sala (name )
        if not sid :
            return jsonify ({'ok':False ,'error':'não foi possível criar (já existe?)'}),400 
        return jsonify ({'ok':True ,'id':sid ,'name':name })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/salas',methods =['DELETE'])
@admin_required 
def admin_salas_delete ():

    try :
        _require_moderador_or_403 ()
    except Exception :
        return jsonify ({'ok':False ,'error':'Permissão negada'}),403 
    data =request .get_json ()or {}
    name =(data .get ('name')or request .form .get ('name')or '').strip ()
    force =bool (data .get ('force')or request .form .get ('force'))
    if not name :
        return jsonify ({'ok':False ,'error':'nome inválido'}),400 
    try :
        if force :

            try :
                deleted =models .delete_users_by_sala (name )
            except Exception :
                deleted =0 

            ok ,reason =models .delete_sala (name )
            if not ok :
                return jsonify ({'ok':False ,'error':reason or 'não foi possível deletar','users_deleted':deleted }),400 
            return jsonify ({'ok':True ,'users_deleted':deleted })
        else :
            ok ,reason =models .delete_sala (name )
            if not ok :
                return jsonify ({'ok':False ,'error':reason or 'não foi possível deletar'}),400 
            return jsonify ({'ok':True })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/salas_ui')
@admin_required 
def admin_salas_ui ():
    try :
        salas =models .list_salas ()
        return render_template ('salas_fragment.html',salas =salas )
    except Exception as e :
        return str (e ),500 


@app .route ('/admin/salas/accounts')
@admin_required 
def admin_salas_accounts ():
    """Retorna JSON com contas (usuários) associadas à `sala` (parâmetro `sala`)."""
    sala =request .args .get ('sala')or ''
    if not sala :
        return jsonify ({'ok':False ,'error':'sala não informada'}),400 
    try :
        users =models .list_users_by_sala (sala )
        return jsonify ({'ok':True ,'users':users })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 


@app .route ('/admin/users',methods =['DELETE'])
@admin_required 
def admin_delete_user ():
    """Deleta uma conta de usuário. Espera JSON com `id` ou form data."""
    data =request .get_json ()or {}
    uid =data .get ('id')or request .form .get ('id')
    if not uid :
        return jsonify ({'ok':False ,'error':'id não informado'}),400 
    try :
        ok ,reason =models .delete_user (uid )
        if not ok :
            return jsonify ({'ok':False ,'error':reason or 'não foi possível deletar'}),400 
        return jsonify ({'ok':True })
    except Exception as e :
        return jsonify ({'ok':False ,'error':str (e )}),500 

if __name__ =='__main__':
    models .init_db ()
    try :
        keep =int (app .config .get ('AVATAR_KEEP_VERSIONS',1 )or 1 )
    except Exception :
        keep =1 
    try :
        interval =int (app .config .get ('AVATAR_CLEANUP_INTERVAL_HOURS',24 )or 24 )
    except Exception :
        interval =24 
    if keep >0 :
        th =threading .Thread (target =_clean_all_avatars_worker ,args =(interval ,))
        th .daemon =True 
        th .start ()
    app .run (debug =True ,use_reloader =False )

