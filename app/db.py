import psycopg2
import pandas as pd
import os


database = os.environ['database']
username = os.environ["username"]
password = os.environ["password"]
host = os.environ["host"]
port = os.environ["port"]





conn = psycopg2.connect(database=database, user=username, password=password, host=host, port=port)


query_sql = 'SELECT VERSION()'

cur = conn.cursor()
cur.execute(query_sql)
cur.fetchone()[0]
print('db connected')

def ex(q):
    cur.execute(q)
    conn.commit()


def create_history():
    q = '''
    CREATE TABLE history(
        id SERIAL PRIMARY KEY,
        coin_name varchar(50),
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP ,
        price FLOAT
    )
    '''
    cur.execute(q)
    conn.commit()


def create_alerts():
    q = '''
    CREATE TABLE alerts(
        id SERIAL PRIMARY KEY,
        email varchar(100),
        coin_name varchar(50) ,
        pchange int
    )
    '''
    cur.execute(q)
    conn.commit()

def check_table(name):
    cur.execute(f"SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_name='{name}')")
    exists = cur.fetchone()[0]
    if exists:
        return True
    else:
        return False


def create_tables():
    if not check_table("history"):
        create_history()
    if not check_table("alerts"):
        create_alerts()

def drop_all():
    q = "DROP TABLE alerts"
    ex(q)

    q = "DROP TABLE history"
    ex(q)




def get(tb_name):
    ex(f"select * from {tb_name}")
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall() , columns=colnames)

def get_price_history(coin_name):
    ex(f"select * from history where coin_name = '{coin_name}' ")
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall() , columns=colnames)


def get_alert_emails(coin_name ,percent_change):
    percent_change = int(percent_change)
    ex(f"select * from alerts where pchange <= {percent_change} AND coin_name = '{coin_name}' ")
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall() , columns=colnames)['email']



def rollback():
    conn.rollback()


def register_price(coin_name , price):
    q = f"INSERT INTO history (coin_name , price) VALUES ('{coin_name}' , {price}) ; "
    ex(q)

def register_alert(email , coin_name , percent_change):
    q = f"INSERT INTO alerts(email , coin_name , pchange) VALUES ('{email}','{coin_name}' , {int(percent_change)}) ; "
    ex(q)

rollback()



create_tables()
