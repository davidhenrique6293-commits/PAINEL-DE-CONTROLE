"""
Handlers separados para adicionar conteúdo em cada página.
Cada página (Atividades, Aula, Reuniões, Eventos, Divulgação) tem seu próprio handler.
"""

import logging 
import models 
from flask import jsonify 
from markupsafe import escape as _escape 

def sanitize_html (s ):
    if s is None :
        return ''
    return _escape (s )


def handle_add_atividades (form_data ):
    """Handler para adicionar conteúdo na página de Atividades.
    
    Args:
        form_data: Dicionário com os dados do formulário
    
    Returns:
        Tupla (sucesso: bool, mensagem: str, content_id: int ou None)
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title',''))
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        materia =sanitize_html (form_data .get ('materia','')).strip ()or None 
        start_date =form_data .get ('start_date','').strip ()or None 
        due_date =form_data .get ('due_date','').strip ()or None 
        kind_subtype =form_data .get ('kind','atividades').strip ()

        if not sala :
            return False ,'Sala é obrigatória',None 
        if not title :
            return False ,'Título é obrigatório',None 

        if kind_subtype not in ('atividades','trabalhos'):
            kind_subtype ='atividades'

        content_id =models .create_content (
        sala =sala ,
        kind ='atividades',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        due_date =due_date ,
        subkind =kind_subtype ,
        materia =materia 
        )

        return True ,'Conteúdo de atividade criado com sucesso',content_id 

    except Exception as e :
        return False ,f'Erro ao criar atividade: {str (e )}',None 


def handle_add_provas (form_data ):
    """Handler para adicionar provas como subkind de 'atividades'.

    Cria um conteúdo com kind='atividades' e subkind='provas'.
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title','')).strip ()
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        materia =sanitize_html (form_data .get ('materia','')).strip ()or None 
        start_date =form_data .get ('start_date','').strip ()or None 

        if not sala :
            return False ,'Sala é obrigatória',None 
        if not title :
            return False ,'Título é obrigatório',None 

        questions =(form_data .get ('questions')or '[]')

        try :
            import json 
            logging .debug ('[handle_add_provas] questions raw length: %s',len (questions ))
            parsed =json .loads (questions )if questions else []
            logging .debug ('[handle_add_provas] parsed questions count: %s',len (parsed ))
            if parsed and isinstance (parsed ,list ):
                first =parsed [0 ]
                if isinstance (first ,dict ):
                    logging .debug ('[handle_add_provas] first question keys: %s',list (first .keys ()))
                    if 'media'in first :
                        logging .debug ('[handle_add_provas] first.media length: %s',len (first .get ('media')or ''))
        except Exception as _e :
            logging .debug ('[handle_add_provas] failed to parse questions for debug: %s',str (_e ))
        content_id =models .create_content (
        sala =sala ,
        kind ='provas',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        due_date =None ,
        subkind =None ,
        materia =materia ,
        questions =questions 
        )


        try :
            models .create_prova (sala =sala ,title =title ,body =body ,author =author or None ,start_date =start_date ,materia =materia ,questions_json =questions ,content_id =content_id )
        except Exception as _e :

            try :
                logging .warning ('create_prova failed: %s',str (_e ))
            except Exception :
                pass 

        return True ,'Prova criada com sucesso',content_id 

    except Exception as e :
        return False ,f'Erro ao criar prova: {str (e )}',None 


def handle_add_aula (form_data ):
    """Handler para adicionar conteúdo na página de Aula.
    
    Adiciona um destino: 'horario' ou 'observacoes'
    
    Args:
        form_data: Dicionário com os dados do formulário
    
    Returns:
        Tupla (sucesso: bool, mensagem: str, content_id: int ou None)
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title','')).strip ()
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        destino =(form_data .get ('destino')or form_data .get ('subkind')or 'horario').strip ().lower ()
        start_date =form_data .get ('start_date','').strip ()or None 

        if not sala :
            return False ,'Sala é obrigatória',None ,None 
        if destino not in ('horario','observacoes'):
            destino ='horario'

        if not title :
            destino_display ='Horário das aulas'if destino =='horario'else 'Organização do almoço'
            title =f"Aula - {destino_display }"
            if sala :
                title =f"{title } ({sala })"

        content_id =models .create_content (
        sala =sala ,
        kind ='aula',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        subkind =destino 
        )

        destino_display ='Horário das aulas'if destino =='horario'else 'Organização do almoço'
        return True ,f'Conteúdo de aula ({destino_display }) criado com sucesso',content_id ,destino 

    except Exception as e :
        return False ,f'Erro ao criar aula: {str (e )}',None ,None 


def handle_add_reunioes (form_data ):
    """Handler para adicionar conteúdo na página de Reuniões.
    
    Adiciona um subtipo: 'turma' ou 'coordenacao'
    
    Args:
        form_data: Dicionário com os dados do formulário
    
    Returns:
        Tupla (sucesso: bool, mensagem: str, content_id: int ou None)
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title',''))
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        tipo =form_data .get ('subkind','turma').strip ().lower ()
        start_date =form_data .get ('start_date','').strip ()or None 
        due_date =form_data .get ('due_date','').strip ()or None 

        if not sala :
            return False ,'Sala é obrigatória',None 
        if not title :
            return False ,'Título é obrigatório',None 
        if tipo not in ('turma','coordenacao'):
            tipo ='turma'

        content_id =models .create_content (
        sala =sala ,
        kind ='reunioes',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        due_date =due_date ,
        subkind =tipo 
        )

        tipo_display ='Turma'if tipo =='turma'else 'Coordenação'
        return True ,f'Reunião ({tipo_display }) criada com sucesso',content_id 

    except Exception as e :
        return False ,f'Erro ao criar reunião: {str (e )}',None 


def handle_add_eventos (form_data ):
    """Handler para adicionar conteúdo na página de Eventos.
    
    Adiciona uma categoria: 'feiras', 'competicoes', 'outros'
    
    Args:
        form_data: Dicionário com os dados do formulário
    
    Returns:
        Tupla (sucesso: bool, mensagem: str, content_id: int ou None)
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title',''))
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        categoria =form_data .get ('categoria','outros').strip ().lower ()
        start_date =form_data .get ('start_date','').strip ()or None 
        due_date =form_data .get ('due_date','').strip ()or None 

        if not sala :
            return False ,'Sala é obrigatória',None 
        if not title :
            return False ,'Título é obrigatório',None 
        if categoria not in ('feiras','competicoes','outros'):
            categoria ='outros'

        content_id =models .create_content (
        sala =sala ,
        kind ='eventos',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        due_date =due_date ,
        subkind =categoria 
        )

        return True ,f'Evento ({categoria .capitalize ()}) criado com sucesso',content_id 

    except Exception as e :
        return False ,f'Erro ao criar evento: {str (e )}',None 


def handle_add_divulgacao (form_data ):
    """Handler para adicionar conteúdo na página de Divulgação.
    
    Adiciona um destino: 'escola' ou 'turma'
    
    Args:
        form_data: Dicionário com os dados do formulário
    
    Returns:
        Tupla (sucesso: bool, mensagem: str, content_id: int ou None)
    """
    try :
        sala =form_data .get ('sala','').strip ()
        title =sanitize_html (form_data .get ('title',''))
        body =sanitize_html (form_data .get ('body',''))
        author =sanitize_html (form_data .get ('author',''))
        destino =form_data .get ('destino','escola').strip ().lower ()
        start_date =form_data .get ('start_date','').strip ()or None 

        if not sala :
            return False ,'Sala é obrigatória',None 
        if not title :
            return False ,'Título é obrigatório',None 
        if destino not in ('escola','turma'):
            destino ='escola'

        content_id =models .create_content (
        sala =sala ,
        kind ='divulgacao',
        title =title ,
        body =body ,
        author =author or None ,
        start_date =start_date ,
        subkind =destino 
        )

        destino_display ='Escola'if destino =='escola'else 'Turma'
        return True ,f'Divulgação ({destino_display }) criada com sucesso',content_id 

    except Exception as e :
        return False ,f'Erro ao criar divulgação: {str (e )}',None 
