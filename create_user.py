from models import init_db ,create_user 
import re 
import getpass 

def main ():
    init_db ()
    email =input ('Email: ').strip ()
    name =input ('Nome: ').strip ()
    sala =input ('Sala (ex: 3C): ').strip ()
    pwd =getpass .getpass ('Senha: ')
    pwd2 =getpass .getpass ('Confirme a senha: ')
    if pwd !=pwd2 :
        print ('Senhas nao conferem')
        return 
    def _is_printable_ascii (value ):
        try :
            return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
        except Exception :
            return False 

    if not _is_printable_ascii (email ):
        print ('Caracteres não permitidos estão sendo utilizados')
        return 
    if name and not _is_printable_ascii (name ):
        print ('Caracteres não permitidos estão sendo utilizados')
        return 
    if sala and not _is_printable_ascii (sala ):
        print ('Caracteres não permitidos estão sendo utilizados')
        return 
    uid =create_user (email ,name ,sala ,pwd )
    print ('Usuario criado id=',uid )

if __name__ =='__main__':
    main ()
