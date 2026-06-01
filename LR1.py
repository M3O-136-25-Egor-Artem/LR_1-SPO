from config import config
import psycopg2
from psycopg2 import extras
import csv

class DB:
    def __init__(self, table):
        self.table = table
        self.conn = psycopg2.connect(**config)
        self.conn.autocommit = True
        self.cursor = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    def create_table(self, columns):
        cols = ', '.join([f"{name} {type}" for name, type in columns.items()])
        query = f"CREATE TABLE IF NOT EXISTS {self.table} ({cols})"
        self.cursor.execute(query)
        print(f"Таблица {self.table} создана или уже существует")
    
    def drop_table(self, if_exists=True):
        if_exists_str = "IF EXISTS " if if_exists else ""
        query = f"DROP TABLE {if_exists_str}{self.table}"
        self.cursor.execute(query)
        print(f"Таблица {self.table} удалена")
    
    def create(self, data):
        cols = ', '.join(data.keys())
        vals = tuple(data.values())
        place = ', '.join(['%s'] * len(data))
        self.cursor.execute(f"INSERT INTO {self.table} ({cols}) VALUES ({place})", vals)
    
    def read(self, where=None, order_by=None, limit=None):
        query = f"SELECT * FROM {self.table}"
        params = []
        
        if where:
            cond = ' AND '.join([f"{k}=%s" for k in where.keys()])
            query += f" WHERE {cond}"
            params.extend(where.values())
        
        if order_by:
            query += f" ORDER BY {order_by}"
        
        if limit:
            query += f" LIMIT %s"
            params.append(limit)
        
        self.cursor.execute(query, tuple(params) if params else None)
        return self.cursor.fetchall()
    
    def update(self, data, where):
        set_clause = ', '.join([f"{k}=%s" for k in data.keys()])
        where_clause = ' AND '.join([f"{k}=%s" for k in where.keys()])
        params = tuple(list(data.values()) + list(where.values()))
        self.cursor.execute(f"UPDATE {self.table} SET {set_clause} WHERE {where_clause}", params)
    
    def delete(self, where):
        cond = ' AND '.join([f"{k}=%s" for k in where.keys()])
        self.cursor.execute(f"DELETE FROM {self.table} WHERE {cond}", tuple(where.values()))
    
    def column_sorted(self, column, order="ASC", where=None):
        query = f"SELECT {column} FROM {self.table}"
        params = []
        
        if where:
            cond = ' AND '.join([f"{k}=%s" for k in where.keys()])
            query += f" WHERE {cond}"
            params.extend(where.values())
        
        query += f" ORDER BY {column} {order}"
        self.cursor.execute(query, tuple(params) if params else None)
        return self.cursor.fetchall()
    
    def get_rows_by_id_range(self, start_id, end_id, order_by=None):
        query = f"SELECT * FROM {self.table} WHERE id BETWEEN %s AND %s"
        
        if order_by:
            query += f" ORDER BY {order_by}"
        
        self.cursor.execute(query, (start_id, end_id))
        return self.cursor.fetchall()
    
    def delete_rows_by_id_range(self, start_id, end_id):
        query = f"DELETE FROM {self.table} WHERE id BETWEEN %s AND %s"
        self.cursor.execute(query, (start_id, end_id))
        count = self.cursor.rowcount
        print(f"Удалено строк: {count}")
        return count
    
    def table_structure(self):
        query = f"""SELECT column_name, data_type, is_nullable, column_default 
                   FROM information_schema.columns WHERE table_name = %s"""
        self.cursor.execute(query, (self.table,))
        return self.cursor.fetchall()
    
    def find_rows_by_column_value(self, column, value, order_by=None, limit=None):
        query = f"SELECT * FROM {self.table} WHERE {column} = %s"
        params = [value]
        
        if order_by:
            query += f" ORDER BY {order_by}"
        
        if limit:
            query += f" LIMIT %s"
            params.append(limit)
        
        self.cursor.execute(query, tuple(params))
        return self.cursor.fetchall()
    
    def add_column(self, column_name, column_type):
        query = f"ALTER TABLE {self.table} ADD COLUMN {column_name} {column_type}"
        self.cursor.execute(query)
        print(f"Столбец {column_name} добавлен")
    
    def drop_column(self, column_name):
        query = f"ALTER TABLE {self.table} DROP COLUMN {column_name}"
        self.cursor.execute(query)
        print(f"Столбец {column_name} удален")
    
    def export_to_csv(self, filename=None):
        if filename is None:
            filename = f"{self.table}_export.csv"
        
        data = self.read()
        if not data:
            print("Таблица пуста")
            return
        
        columns = data[0].keys()
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            writer.writerows(data)
        
        print(f"Таблица экспортирована в {filename}")
        return filename
    
    def import_from_csv(self, filename):
        with open(filename, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            count = 0
            for row in reader:
                self.create(row)
                count += 1
        
        print(f"Импортировано строк: {count}")
        return count