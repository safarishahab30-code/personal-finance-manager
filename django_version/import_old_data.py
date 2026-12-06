import os
import sqlite3
import django
from datetime import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from finance.models import Category, Transaction, Budget, PiggyBank

def migrate_data():
    old_db_path = os.path.join('..', 'data', 'finance.db')
    if not os.path.exists(old_db_path):
        print(f"[!] فایل دیتابیس فلسک در مسیر {old_db_path} پیدا نشد!")
        return

    print("[*] اتصال به دیتابیس قدیمی فلسک...")
    conn = sqlite3.connect(old_db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    print("[*] در حال انتقال کاربران...")
    cursor.execute("SELECT * FROM users")
    old_users = cursor.fetchall()
    user_id_map = {}

    for ou in old_users:
        username = ou['username']
        user_obj, created = User.objects.get_or_create(username=username)
        if created:
            pwd_hash = ou['password_hash'] if 'password_hash' in ou.keys() else make_password('123456')
            user_obj.password = pwd_hash
            if 'email' in ou.keys() and ou['email']:
                user_obj.email = ou['email']
            user_obj.is_staff = True
            user_obj.save()
            print(f"  + کاربر جدید ساخته شد: {username}")
        else:
            print(f"  - کاربر از قبل وجود داشت: {username}")
        user_id_map[ou['id']] = user_obj

    print("[*] در حال استخراج و ایجاد دسته‌بندی‌ها...")
    cursor.execute("SELECT DISTINCT category, type FROM transactions WHERE category IS NOT NULL AND category != ''")
    old_cats = cursor.fetchall()
    category_map = {}

    for oc in old_cats:
        cat_name = oc['category']
        cat_type = oc['type'] if oc['type'] in ['income', 'expense'] else 'expense'
        cat_obj, _ = Category.objects.get_or_create(
            name=cat_name,
            type=cat_type
        )
        category_map[(cat_name, cat_type)] = cat_obj
    print(f"  > تعداد {len(category_map)} دسته‌بندی شناسایی و ثبت شد.")

    print("[*] در حال انتقال تراکنش‌ها...")
    cursor.execute("SELECT * FROM transactions")
    old_transactions = cursor.fetchall()
    trans_count = 0

    for ot in old_transactions:
        old_uid = ot['user_id']
        if old_uid not in user_id_map:
            continue
        user_obj = user_id_map[old_uid]

        t_title = ot['title'] if 'title' in ot.keys() and ot['title'] else 'بدون عنوان'
        t_amount = ot['amount'] or 0
        t_type = ot['type'] if ot['type'] in ['income', 'expense'] else 'expense'
        t_cat_name = ot['category'] if 'category' in ot.keys() else None
        
        category_obj = category_map.get((t_cat_name, t_type)) if t_cat_name else None

        raw_date = ot['date'] if 'date' in ot.keys() else None
        t_date = datetime.now().date()
        if raw_date:
            try:
                t_date = datetime.strptime(str(raw_date).split()[0], '%Y-%m-%d').date()
            except ValueError:
                pass

        t_account = ot['account'] if 'account' in ot.keys() else None
        t_note = ot['note'] if 'note' in ot.keys() else None

        Transaction.objects.get_or_create(
            user=user_obj,
            title=t_title,
            amount=t_amount,
            date=t_date,
            defaults={
                'transaction_type': t_type,
                'category': category_obj,
                'account': t_account,
                'note': t_note
            }
        )
        trans_count += 1

    print(f"  > تعداد {trans_count} تراکنش پردازش شد.")

    print("[*] در حال انتقال بودجه‌ها...")
    try:
        cursor.execute("SELECT * FROM budgets")
        old_budgets = cursor.fetchall()
        for ob in old_budgets:
            old_uid = ob['user_id']
            if old_uid not in user_id_map:
                continue
            user_obj = user_id_map[old_uid]
            b_cat_name = ob['category']
            category_obj = category_map.get((b_cat_name, 'expense')) or category_map.get((b_cat_name, 'income'))
            
            if category_obj:
                Budget.objects.get_or_create(
                    user=user_obj,
                    category=category_obj,
                    month=ob['month'],
                    defaults={'amount': ob['limit_amount']}
                )
        print("  > بودجه‌ها با موفقیت منتقل شدند.")
    except Exception as e:
        print(f"  [!] انتقال بودجه‌ها رد شد یا جدول وجود نداشت: {e}")

    print("[*] در حال انتقال قلک‌ها و پس‌اندازها...")
    try:
        cursor.execute("SELECT * FROM savings_goals")
        old_savings = cursor.fetchall()
        for os_item in old_savings:
            old_uid = os_item['user_id']
            if old_uid not in user_id_map:
                continue
            user_obj = user_id_map[old_uid]

            deadline_date = None
            if 'deadline' in os_item.keys() and os_item['deadline']:
                try:
                    deadline_date = datetime.strptime(str(os_item['deadline']).split()[0], '%Y-%m-%d').date()
                except ValueError:
                    pass

            PiggyBank.objects.get_or_create(
                user=user_obj,
                title=os_item['title'],
                defaults={
                    'target_amount': os_item['target_amount'],
                    'current_amount': os_item['current_amount'] or 0,
                    'deadline': deadline_date
                }
            )
        print("  > قلک‌ها با موفقیت منتقل شدند.")
    except Exception as e:
        print(f"  [!] انتقال قلک‌ها رد شد یا جدول وجود نداشت: {e}")

    conn.close()
    print("[*] عملیات انتقال داده‌ها با موفقیت به پایان رسید! ✨")

if __name__ == '__main__':
    migrate_data()
