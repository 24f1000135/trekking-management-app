from flask import Blueprint, request, jsonify, current_app, g
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps
from models import db, User, Trek, Booking

api = Blueprint("api", __name__, url_prefix="/api")

@api.route("/health", methods=['GET'])
def health():
    return jsonify({"status": "ok"}), 200

def make_token(user):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps({"user_id": user.id, "role": user.role})


def token_required(role=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return jsonify({"error": "Missing bearer token"}), 401

            serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            try:
                data = serializer.loads(header[7:], max_age=86400)
            except SignatureExpired:
                return jsonify({"error": "Token expired"}), 401
            except BadSignature:
                return jsonify({"error": "Invalid token"}), 401

            user = User.query.get(data["user_id"])
            if not user or user.is_blacklisted:
                return jsonify({"error": "Account not allowed"}), 403
            if role and user.role != role:
                return jsonify({"error": "Forbidden for your role"}), 403

            g.user = user
            return func(*args, **kwargs)
        return wrapper
    return decorator


def trek_to_dict(trek):
    return {
        "id": trek.id,
        "title": trek.title,
        "location": trek.location,
        "difficulty": trek.difficulty,
        "duration": trek.duration,
        "total_slots": trek.total_slots,
        "available_slots": trek.available_slots,
        "status": trek.status,
        "start_date": trek.start_date.strftime("%Y-%m-%d"),
        "end_date": trek.end_date.strftime("%Y-%m-%d"),
        "staff_id": trek.staff_id
    }


def booking_to_dict(booking):
    return {
        "id": booking.id,
        "trek_id": booking.trek_id,
        "trek_title": booking.trek.title,
        "status": booking.status,
        "payment_status": booking.payment_status,
        "booking_date": booking.booking_date.strftime("%Y-%m-%d %H:%M")
    }


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


# ---------- Auth ----------

@api.route("/register", methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')

    if not name or not email or not password:
        return jsonify({"error": "name, email and password are required"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    new_trekker = User(name=name,
                       email=email,
                       contact=data.get('contact'),
                       role='Trekker',
                       password=generate_password_hash(password),
                       is_blacklisted=False)
    db.session.add(new_trekker)
    db.session.commit()
    return jsonify({"message": "Registered", "user_id": new_trekker.id}), 201


@api.route("/login", methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=data.get('email')).first()

    if not user or not check_password_hash(user.password, data.get('password') or ""):
        return jsonify({"error": "Invalid email or password"}), 401
    if user.is_blacklisted:
        return jsonify({"error": "Account suspended"}), 403
    if user.role == "Staff" and user.staff_profile.staff_status != "Approved":
        return jsonify({"error": "Staff account not approved"}), 403

    return jsonify({"token": make_token(user), "role": user.role, "name": user.name})


# ---------- Treks ----------

@api.route("/treks", methods=['GET'])
@token_required()
def list_treks():
    query = Trek.query.filter_by(is_removed=False)
    if g.user.role == "Trekker":
        query = query.filter_by(status="Open")

    search = request.args.get('search')
    difficulty = request.args.get('difficulty')
    location = request.args.get('location')
    if search:
        query = query.filter(Trek.title.ilike(f"%{search}%"))
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f"%{location}%"))

    result = []
    for trek in query.all():
        result.append(trek_to_dict(trek))
    return jsonify(result)


@api.route("/treks/<int:trek_id>", methods=['GET'])
@token_required()
def get_trek(trek_id):
    trek = Trek.query.get(trek_id)
    if not trek or trek.is_removed:
        return jsonify({"error": "Trek not found"}), 404
    return jsonify(trek_to_dict(trek))


@api.route("/treks", methods=['POST'])
@token_required("Admin")
def create_trek():
    data = request.get_json(silent=True) or {}
    start_date = parse_date(data.get('start_date'))
    end_date = parse_date(data.get('end_date'))

    if not data.get('title') or not data.get('location') or not data.get('difficulty'):
        return jsonify({"error": "title, location and difficulty are required"}), 400
    if not start_date or not end_date:
        return jsonify({"error": "Dates must be in YYYY-MM-DD format"}), 400
    if end_date <= start_date:
        return jsonify({"error": "End date must be after start date"}), 400

    try:
        total_slots = int(data.get('total_slots'))
    except (ValueError, TypeError):
        return jsonify({"error": "total_slots must be a number"}), 400
    if total_slots <= 0:
        return jsonify({"error": "total_slots must be greater than 0"}), 400

    new_trek = Trek(title=data['title'],
                    location=data['location'],
                    difficulty=data['difficulty'],
                    total_slots=total_slots,
                    available_slots=total_slots,
                    start_date=start_date,
                    end_date=end_date,
                    duration=(end_date - start_date).days + 1,
                    status="Pending")
    db.session.add(new_trek)
    db.session.commit()
    return jsonify(trek_to_dict(new_trek)), 201


@api.route("/treks/<int:trek_id>", methods=['PUT'])
@token_required("Admin")
def update_trek(trek_id):
    trek = Trek.query.get(trek_id)
    if not trek or trek.is_removed:
        return jsonify({"error": "Trek not found"}), 404

    data = request.get_json(silent=True) or {}
    if 'title' in data:
        trek.title = data['title']
    if 'location' in data:
        trek.location = data['location']
    if 'difficulty' in data:
        trek.difficulty = data['difficulty']
    if 'status' in data:
        trek.status = data['status']

    if 'start_date' in data or 'end_date' in data:
        start_date = parse_date(data.get('start_date')) or trek.start_date
        end_date = parse_date(data.get('end_date')) or trek.end_date
        if end_date <= start_date:
            return jsonify({"error": "End date must be after start date"}), 400
        trek.start_date = start_date
        trek.end_date = end_date
        trek.duration = (end_date - start_date).days + 1

    if 'total_slots' in data:
        try:
            new_total = int(data['total_slots'])
        except (ValueError, TypeError):
            return jsonify({"error": "total_slots must be a number"}), 400
        booked = Booking.query.filter_by(trek_id=trek_id, status="Booked").count()
        if new_total < booked:
            return jsonify({"error": "total_slots is less than current bookings"}), 400
        trek.total_slots = new_total
        trek.available_slots = new_total - booked

    db.session.commit()
    return jsonify(trek_to_dict(trek))


@api.route("/treks/<int:trek_id>", methods=['DELETE'])
@token_required("Admin")
def delete_trek(trek_id):
    trek = Trek.query.get(trek_id)
    if not trek or trek.is_removed:
        return jsonify({"error": "Trek not found"}), 404
    trek.is_removed = True
    db.session.commit()
    return jsonify({"message": "Trek removed"})


# ---------- Bookings ----------

@api.route("/bookings", methods=['GET'])
@token_required("Trekker")
def my_bookings():
    result = []
    for booking in Booking.query.filter_by(user_id=g.user.id).all():
        result.append(booking_to_dict(booking))
    return jsonify(result)


@api.route("/bookings", methods=['POST'])
@token_required("Trekker")
def create_booking():
    data = request.get_json(silent=True) or {}
    trek = Trek.query.get(data.get('trek_id'))

    if not trek or trek.is_removed or trek.status != "Open":
        return jsonify({"error": "Trek not available"}), 404
    if trek.available_slots <= 0:
        return jsonify({"error": "No slots available"}), 409
    if Booking.query.filter_by(trek_id=trek.id, user_id=g.user.id).first():
        return jsonify({"error": "You can only book a trek once"}), 409

    booking = Booking(trek_id=trek.id, user_id=g.user.id, status="Booked", payment_status="Unpaid")
    trek.available_slots -= 1
    db.session.add(booking)
    db.session.commit()
    return jsonify(booking_to_dict(booking)), 201


@api.route("/bookings/<int:booking_id>/cancel", methods=['POST'])
@token_required("Trekker")
def cancel_booking(booking_id):
    booking = Booking.query.get(booking_id)
    if not booking or booking.user_id != g.user.id:
        return jsonify({"error": "Booking not found"}), 404
    if booking.status != "Booked":
        return jsonify({"error": "This booking cannot be cancelled"}), 400

    booking.status = "Cancelled"
    booking.trek.available_slots += 1
    db.session.commit()
    return jsonify(booking_to_dict(booking))


@api.route("/bookings/<int:booking_id>/pay", methods=['POST'])
@token_required("Trekker")
def pay_booking(booking_id):
    booking = Booking.query.get(booking_id)
    if not booking or booking.user_id != g.user.id:
        return jsonify({"error": "Booking not found"}), 404
    if booking.payment_status == "Paid":
        return jsonify({"error": "Already paid"}), 400
    if booking.status != "Booked":
        return jsonify({"error": "Cannot pay for a cancelled or completed booking"}), 400

    booking.payment_status = "Paid"
    db.session.commit()
    return jsonify(booking_to_dict(booking))