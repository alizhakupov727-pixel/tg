import asyncio
import pandas as pd
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv("parser.env")
DB_DSN = os.getenv("DB_DSN")

async def export_to_excel():
    while True:
        print("🚀 Начинаю автоматическую выгрузку в Excel...")
        try:
            conn = await asyncpg.connect(DB_DSN)
            
            query = """
                SELECT 
                    created_at AS "Дата", 
                    title AS "Вакансия", 
                    contact AS "Контакты",
                    description AS "Полный текст",
                    is_published AS "Опубликовано"
                FROM job_posting_sources
                WHERE created_at >= CURRENT_DATE  -- Берет только вакансии за СЕГОДНЯ
                ORDER BY created_at DESC
            """
            
            rows = await conn.fetch(query)
            
            if rows:
                df = pd.DataFrame([dict(r) for r in rows])
                
                if 'Дата' in df.columns:
                    df['Дата'] = df['Дата'].dt.tz_localize(None)

                filename = "analytics_report.xlsx"
                
                writer = pd.ExcelWriter(filename, engine='xlsxwriter')
                df.to_excel(writer, sheet_name='Vacancies', index=False)
                
                workbook  = writer.book
                worksheet = writer.sheets['Vacancies']

                
                header_format = workbook.add_format({
                    'bold': True,
                    'text_wrap': False,
                    'valign': 'vcenter',
                    'fg_color': '#D7E4BC',
                    'border': 1
                })

                wrap_format = workbook.add_format({
                    'text_wrap': True,
                    'valign': 'top'
                })

                for i, col in enumerate(df.columns):
                    column_len = df[col].astype(str).str.len().max()
                    column_len = max(column_len, len(col)) + 2
                    
                    if column_len > 60:
                        column_len = 60
                    
                    worksheet.set_column(i, i, column_len, wrap_format)
                    
                    worksheet.write(0, i, col, header_format)

                writer.close()
                print(f"✅ Файл успешно обновлен и отформатирован: {filename}")
            else:
                print("⚠️ В базе нет данных для выгрузки.")

            await conn.close()
            
        except Exception as e:
            print(f"❌ Ошибка выгрузки: {e}")

        print("😴 Следующее обновление через 30 минут...")
        await asyncio.sleep(1800)

if __name__ == '__main__':
    try:
        asyncio.run(export_to_excel())
    except KeyboardInterrupt:
        print("🛑 Скрипт остановлен пользователем.")