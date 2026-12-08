from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from validation import text, number, rows, require_row
TITLE = 'Inventory & Billing Manager'

def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,sku TEXT NOT NULL UNIQUE,name TEXT NOT NULL,price_paise INTEGER NOT NULL,stock INTEGER NOT NULL CHECK(stock>=0))')
    db.execute('CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,request_id TEXT NOT NULL UNIQUE,product_id INTEGER NOT NULL REFERENCES products(id),sku TEXT NOT NULL,name TEXT NOT NULL,customer TEXT NOT NULL,quantity INTEGER NOT NULL,unit_paise INTEGER NOT NULL,total_paise INTEGER NOT NULL,created_at TEXT NOT NULL)')

def state(db):
    return {'products': rows(db, 'SELECT * FROM products ORDER BY name'), 'sales': rows(db, 'SELECT * FROM sales ORDER BY id DESC')}

def money(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not Decimal('0.01') <= amount <= Decimal('1000000') or amount * 100 != (amount * 100).to_integral_value():
            raise ValueError('Price must be 0.01 to 1,000,000 with at most two decimal places.')
        return int(amount * 100)
    except InvalidOperation:
        raise ValueError('Enter a valid price.') from None

def action(db, data):
    action = text(data, 'action')
    if action == 'product':
        values = (text(data, 'sku', 40).upper(), text(data, 'name'), money(data.get('price', '')), number(data, 'stock', 0))
        db.execute('INSERT INTO products(sku,name,price_paise,stock) VALUES(?,?,?,?)', values)
        return {'message': 'Product added.'}
    if action == 'restock':
        identifier, quantity = (number(data, 'product_id'), number(data, 'quantity'))
        require_row(db, 'products', identifier)
        db.execute('UPDATE products SET stock=stock+? WHERE id=?', (quantity, identifier))
        return {'message': 'Stock updated.'}
    if action == 'sale':
        identifier, quantity = (number(data, 'product_id'), number(data, 'quantity'))
        customer, request_id = (text(data, 'customer'), text(data, 'request_id', 100))
        db.execute('UPDATE products SET stock=stock WHERE id=?', (identifier,))
        previous = db.execute('SELECT * FROM sales WHERE request_id=?', (request_id,)).fetchone()
        if previous:
            if previous['product_id'] != identifier or previous['quantity'] != quantity or previous['customer'] != customer:
                raise ValueError('Request ID already belongs to another sale.')
            return {'sale_id': previous['id']}
        p = require_row(db, 'products', identifier)
        changed = db.execute('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?', (quantity, identifier, quantity)).rowcount
        if not changed:
            raise ValueError('Not enough stock. Reduce quantity or restock first.')
        identifier = db.execute('INSERT INTO sales(request_id,product_id,sku,name,customer,quantity,unit_paise,total_paise,created_at) VALUES(?,?,?,?,?,?,?,?,?)', (request_id, identifier, p['sku'], p['name'], customer, quantity, p['price_paise'], quantity * p['price_paise'], datetime.now(timezone.utc).isoformat(timespec='seconds'))).lastrowid
        return {'sale_id': identifier}
    raise ValueError('Unknown action.')
