import sys
import os
import sqlite3
import json
from http.server import SimpleHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

# سێرڤەری ئۆنلاین پۆرتەکە خۆی دیاری دەکات، ئەگەر نەبوو پۆرتەکە دەبێتە 8080
PORT = int(os.environ.get("PORT", 8080))
DB_FILE = "drivers_db.sqlite"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS drivers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            carNumber TEXT, alignment TEXT, carType TEXT, ownerName TEXT,
            firstName TEXT, fatherName TEXT, grandFatherName TEXT, greatGrandFatherName TEXT,
            lastName TEXT, motherName TEXT, nationalId TEXT, birthDate TEXT,
            governorate TEXT, areaName TEXT
        )
    ''')
    conn.commit()
    conn.close()

class MyHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == '/get_records':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM drivers")
            rows = cursor.fetchall()
            conn.close()
            
            records = [dict(row) for row in rows]
            self.wfile.write(json.dumps(records).encode('utf-8'))
            return
            
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == '/save_record':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id FROM drivers 
                WHERE firstName=? AND fatherName=? AND grandFatherName=?
            """, (data['firstName'], data['fatherName'], data['grandFatherName']))
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute("""
                    UPDATE drivers SET 
                    carNumber=?, alignment=?, carType=?, ownerName=?, greatGrandFatherName=?,
                    lastName=?, motherName=?, nationalId=?, birthDate=?, governorate=?, areaName=?
                    WHERE id=?
                """, (data['carNumber'], data['alignment'], data['carType'], data['ownerName'],
                      data['greatGrandFatherName'], data['lastName'], data['motherName'],
                      data['nationalId'], data['birthDate'], data['governorate'], data['areaName'], existing[0]))
                message = "تم تحديث البيانات بنجاح!"
            else:
                cursor.execute("""
                    INSERT INTO drivers (carNumber, alignment, carType, ownerName, firstName, fatherName, 
                    grandFatherName, greatGrandFatherName, lastName, motherName, nationalId, birthDate, governorate, areaName)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (data['carNumber'], data['alignment'], data['carType'], data['ownerName'],
                      data['firstName'], data['fatherName'], data['grandFatherName'], data['greatGrandFatherName'],
                      data['lastName'], data['motherName'], data['nationalId'], data['birthDate'], data['governorate'], data['areaName']))
                message = "تم حفظ الاسم بنجاح!"
                
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "message": message}).encode('utf-8'))
            return

if __name__ == '__main__':
    init_db()
    print(f"Server started on port {PORT}")
    # لێرەدا دەبێت بەتاڵ بێت بۆ ئەوەی سێرڤەری ئۆنلاین پەسەندی بکات
    server = HTTPServer(('0.0.0.0', PORT), MyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
