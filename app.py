from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Product, Cart, Wishlist, Order, OrderItem
from flask_bcrypt import Bcrypt
import os

app = Flask(__name__)
app.secret_key = "replace-with-a-secure-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
bcrypt = Bcrypt(app)

with app.app_context():
    db.create_all()
    # create an admin user if none exist
    if not User.query.filter_by(username="admin").first():
        pw = bcrypt.generate_password_hash("admin123").decode()
        admin = User(username="admin", password=pw, is_admin=True)
        db.session.add(admin)
        db.session.commit()
    # create sample products if empty
    if Product.query.count() == 0:
        samples = [
            Product(name="Sneakers", price=1200, image="/static/images/sneakers.jpg", category="Footwear",
                    description="Comfortable stylish sneakers."),
            Product(name="Running Shoes", price=1500, image="/static/images/running_shoe.jpg", category="Footwear",
                    description="Perfect for daily running."),
            Product(name="Casual Shoes", price=1100, image="/static/images/casual_shoes.jpg", category="Footwear",
                    description="Ideal for casual outings."),

            Product(name="Headphones", price=850, image="/static/images/headphone.jpg", category="Electronics",
                    description="High-quality over-ear headphones."),
            Product(name="Earbuds", price=699, image="/static/images/earbuds.jpg", category="Electronics",
                    description="Wireless earbuds with great sound."),
            Product(name="Bluetooth Speaker", price=899, image="/static/images/speaker.jpg", category="Electronics",
                    description="Portable mini speaker."),

            Product(name="Smart Watch", price=999, image="/static/images/smartwatch.jpg", category="Accessories",
                    description="Fitness & notification tracking."),
            Product(name="Analog Watch", price=1299, image="/static/images/analog.jpg", category="Accessories",
                    description="Classic analog wristwatch."),
            Product(name="Sports Watch", price=1499, image="/static/images/sports_watch.jpg", category="Accessories",
                    description="Sporty waterproof watch."),

            Product(name="T-Shirt", price=399, image="/static/images/tshirt.jpg", category="Clothing",
                    description="Soft cotton T-shirt."),
            Product(name="Hoodie", price=899, image="/static/images/hoodie.jpg", category="Clothing",
                    description="Warm comfortable hoodie."),
            Product(name="Jacket", price=1499, image="/static/images/jacket.jpg", category="Clothing",
                    description="Trendy denim jacket."),

            Product(name="Backpack", price=650, image="/static/images/bagpack.jpg", category="Bags",
                    description="Durable waterproof backpack."),
            Product(name="Handbag", price=1100, image="/static/images/handbag.jpg", category="Bags",
                    description="Stylish handbag for women."),
            Product(name="Travel Bag", price=1200, image="/static/images/travelbag.jpg", category="Bags",
                    description="Spacious travel bag."),

            Product(name="Perfume", price=750, image="/static/images/perfume.jpg", category="Cosmetics",
                    description="Long-lasting perfume."),
            Product(name="Lipstick", price=299, image="/static/images/lipstick.jpg", category="Cosmetics",
                    description="Matte finish lipstick."),
            Product(name="Face Cream", price=349, image="/static/images/cream.jpg", category="Cosmetics",
                    description="Moisturizing face cream."),

            Product(name="Water Bottle", price=250, image="/static/images/bottle.jpg", category="Home",
                    description="Insulated steel bottle."),
            Product(name="Desk Lamp", price=499, image="/static/images/desk_lamp.jpg", category="Home",
                    description="LED adjustable desk lamp."),
        ]

        db.session.add_all(samples)
        db.session.commit()

# ---------- Helpers ----------
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return User.query.get(uid)

def require_login():
    if not session.get("user_id"):
        flash("Please login first.", "warning")
        return False
    return True

def require_admin():
    u = current_user()
    return u and u.is_admin

# ---------- AUTH ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if User.query.filter_by(username=username).first():
            flash("Username taken", "danger")
            return redirect(url_for("register"))
        pw = bcrypt.generate_password_hash(password).decode()
        user = User(username=username, password=pw)
        db.session.add(user); db.session.commit()
        flash("Registered. Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["username"] = user.username
            session["is_admin"] = user.is_admin
            flash("Logged in", "success")
            return redirect(url_for("index"))
        flash("Invalid credentials", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out", "info")
    return redirect(url_for("index"))

# ---------- PRODUCT LIST / SEARCH / FILTER ----------
@app.route("/index")
@app.route("/home")
@app.route("/products")
@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sort = request.args.get("sort", "")
    products = Product.query

    if q:
        products = products.filter(Product.name.ilike(f"%{q}%") | Product.description.ilike(f"%{q}%"))
    if category:
        products = products.filter_by(category=category)
    if sort == "low":
        products = products.order_by(Product.price.asc())
    elif sort == "high":
        products = products.order_by(Product.price.desc())

    products = products.all()
    categories = [p.category for p in Product.query.with_entities(Product.category).distinct()]
    return render_template("index.html", products=products, categories=categories, q=q, category=category, sort=sort)

@app.route("/product/<int:id>")
def product_detail(id):
    p = Product.query.get_or_404(id)
    return render_template("product.html", p=p)

# ---------- CART ----------
@app.route("/add_to_cart/<int:pid>")
def add_to_cart(pid):
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    item = Cart.query.filter_by(user_id=uid, product_id=pid).first()
    if item:
        item.quantity += 1
    else:
        item = Cart(user_id=uid, product_id=pid, quantity=1)
        db.session.add(item)
    db.session.commit()
    flash("Added to cart", "success")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart")
def view_cart():
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    items = Cart.query.filter_by(user_id=uid).all()
    cart_items = []
    total = 0
    for it in items:
        p = Product.query.get(it.product_id)
        line = {"cart_id": it.id, "product": p, "qty": it.quantity, "total": p.price * it.quantity}
        cart_items.append(line)
        total += line["total"]
    return render_template("cart.html", items=cart_items, total=total)

@app.route("/update_cart/<int:cart_id>", methods=["POST"])
def update_cart(cart_id):
    qty = int(request.form.get("qty",1))
    it = Cart.query.get_or_404(cart_id)
    if qty <= 0:
        db.session.delete(it)
    else:
        it.quantity = qty
    db.session.commit()
    return redirect(url_for("view_cart"))

@app.route("/remove_from_cart/<int:cart_id>")
def remove_from_cart(cart_id):
    it = Cart.query.get_or_404(cart_id)
    db.session.delete(it); db.session.commit()
    flash("Removed from cart", "info")
    return redirect(url_for("view_cart"))

# ---------- WISHLIST ----------
@app.route("/add_to_wishlist/<int:pid>")
def add_to_wishlist(pid):
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    if not Wishlist.query.filter_by(user_id=uid, product_id=pid).first():
        db.session.add(Wishlist(user_id=uid, product_id=pid)); db.session.commit()
        flash("Added to wishlist", "success")
    return redirect(request.referrer or url_for("index"))

@app.route("/wishlist")
def view_wishlist():
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    items = Wishlist.query.filter_by(user_id=uid).all()
    w = []
    for it in items:
        p = Product.query.get(it.product_id)
        w.append({"id": it.id, "product": p})
    return render_template("wishlist.html", items=w)

@app.route("/remove_wishlist/<int:id>")
def remove_wishlist(id):
    it = Wishlist.query.get_or_404(id)
    db.session.delete(it); db.session.commit()
    flash("Removed from wishlist", "info")
    return redirect(url_for("view_wishlist"))

# ---------- CHECKOUT / PAYMENT (FAKE) ----------
@app.route("/checkout", methods=["GET","POST"])
def checkout():
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    items = Cart.query.filter_by(user_id=uid).all()
    if not items:
        flash("Cart empty", "warning")
        return redirect(url_for("index"))

    cart_items = []
    total = 0
    for it in items:
        p = Product.query.get(it.product_id)
        cart_items.append({"product": p, "qty": it.quantity, "subtotal": p.price * it.quantity})
        total += p.price * it.quantity

    if request.method == "POST":
        # fake payment processing
        address = request.form.get("address")
        order = Order(user_id=uid, total_amount=total, address=address)
        db.session.add(order); db.session.commit()
        for it in items:
            p = Product.query.get(it.product_id)
            oi = OrderItem(order_id=order.id, product_id=p.id, quantity=it.quantity, price=p.price)
            db.session.add(oi)
        # clear cart
        Cart.query.filter_by(user_id=uid).delete()
        db.session.commit()
        flash("Order placed successfully!", "success")
        return redirect(url_for("orders"))
    return render_template("checkout.html", items=cart_items, total=total)

# ---------- ORDERS / HISTORY ----------
@app.route("/orders")
def orders():
    if not require_login():
        return redirect(url_for("login"))
    uid = session["user_id"]
    orders = Order.query.filter_by(user_id=uid).order_by(Order.created_on.desc()).all()
    full = []
    for o in orders:
        items = OrderItem.query.filter_by(order_id=o.id).all()
        products = []
        for it in items:
            p = Product.query.get(it.product_id)
            products.append({"product": p, "qty": it.quantity, "price": it.price})
        full.append({"order": o, "items": products})
    return render_template("orders.html", orders=full)

# ---------- ADMIN PANEL ----------
@app.route("/admin")
def admin_dashboard():
    if not require_admin():
        flash("Admin access only", "danger")
        return redirect(url_for("index"))
    prods = Product.query.all()
    return render_template("admin_dashboard.html", products=prods)

@app.route("/admin/add", methods=["GET","POST"])
def admin_add():
    if not require_admin():
        flash("Admin access only", "danger")
        return redirect(url_for("index"))
    if request.method == "POST":
        name = request.form["name"]
        price = float(request.form["price"])
        image = request.form["image"]
        category = request.form["category"]
        desc = request.form["description"]
        p = Product(name=name, price=price, image=image, category=category, description=desc)
        db.session.add(p); db.session.commit()
        flash("Product added", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("add_edit_product.html", action="Add", product=None)

@app.route("/admin/edit/<int:id>", methods=["GET","POST"])
def admin_edit(id):
    if not require_admin():
        flash("Admin access only", "danger")
        return redirect(url_for("index"))
    p = Product.query.get_or_404(id)
    if request.method == "POST":
        p.name = request.form["name"]
        p.price = float(request.form["price"])
        p.image = request.form["image"]
        p.category = request.form["category"]
        p.description = request.form["description"]
        db.session.commit()
        flash("Updated", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("add_edit_product.html", action="Edit", product=p)

@app.route("/admin/delete/<int:id>")
def admin_delete(id):
    if not require_admin():
        flash("Admin access only", "danger")
        return redirect(url_for("index"))
    p = Product.query.get_or_404(id)
    db.session.delete(p); db.session.commit()
    flash("Deleted", "info")
    return redirect(url_for("admin_dashboard"))

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)
