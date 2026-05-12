import csv 
import argparse 
import random 
import string 
import re 
import models 


def gen_password (length =8 ):
    chars =string .ascii_letters +string .digits 
    return ''.join (random .choice (chars )for _ in range (length ))


def import_csv (path ,report_path ='import_report.csv'):
    models .init_db ()
    successes =[]
    errors =[]
    with open (path ,newline ='',encoding ='utf-8')as f :
        reader =csv .DictReader (f )
        for i ,row in enumerate (reader ,start =1 ):
            email =(row .get ('email')or '').strip ()
            name =(row .get ('name')or '').strip ()or None 
            sala =(row .get ('sala')or '').strip ()
            password =(row .get ('password')or '').strip ()
            if not email or not sala :
                errors .append ({'line':i ,'email':email ,'error':'email or sala missing'})
                continue 

            def _is_printable_ascii (value ):
                try :
                    return bool (re .match (r'^[\x20-\x7E]+$',str (value )))
                except Exception :
                    return False 

            if not _is_printable_ascii (email )or (name and not _is_printable_ascii (name ))or (sala and not _is_printable_ascii (sala )):
                errors .append ({'line':i ,'email':email ,'error':'Caracteres não permitidos estão sendo utilizados'})
                continue 
            if not password :
                password =gen_password (10 )
            try :
                uid =models .create_user (email ,name or '',sala ,password )
                successes .append ({'line':i ,'email':email ,'id':uid ,'password':password })
            except Exception as e :
                errors .append ({'line':i ,'email':email ,'error':str (e )})

    with open (report_path ,'w',newline ='',encoding ='utf-8')as rf :
        fieldnames =['line','email','id','password','error']
        writer =csv .DictWriter (rf ,fieldnames =fieldnames )
        writer .writeheader ()
        for s in successes :
            writer .writerow ({'line':s ['line'],'email':s ['email'],'id':s ['id'],'password':s ['password'],'error':''})
        for e in errors :
            writer .writerow ({'line':e ['line'],'email':e .get ('email',''),'id':'','password':'','error':e ['error']})

    print (f"Imported: {len (successes )}; Errors: {len (errors )}")
    print (f"Report written to {report_path }")


if __name__ =='__main__':
    parser =argparse .ArgumentParser (description ='Import users from CSV (email,name,sala,password)')
    parser .add_argument ('csvfile',help ='Path to users CSV')
    parser .add_argument ('--report',help ='Path to output report CSV',default ='import_report.csv')
    args =parser .parse_args ()
    import_csv (args .csvfile ,args .report )
