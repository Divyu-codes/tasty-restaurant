# 🍕 Tasty Restaurant - Full Stack Web Application

A dynamic and responsive restaurant management web application built with **Django**. It features a complete food ordering system, table reservations, and a user-friendly checkout process tailored for local delivery in New Delhi.

🔗 **Live Demo:** [https://Divyajyoti12.pythonanywhere.com](https://Divyajyoti12.pythonanywhere.com)
*(Admin credentials available on request for portfolio review)*

---

## ✨ Key Features

### 🍔 Food Ordering System
- **Interactive Menu:** Browse items with images, descriptions, and dynamic pricing.
- **Smart Offers:** Automatic application of offers like "Buy 1 Get 1 Free" and "Happy Hours" discounts.
- **Real-time Cart:** Add, update quantities, and remove items seamlessly.
- **Area-Specific Delivery:** Checkout validates delivery locations (e.g., Connaught Place, Karol Bagh) and calculates delivery fees dynamically.

### 📅 Table Reservations
- **Booking System:** Users can reserve tables by selecting date, time slots, and number of guests.
- **Special Requests:** Option to add notes for celebrations or seating preferences.

### 🔐 User Management
- **Authentication:** Secure Signup and Login functionality.
- **Admin Panel:** Fully customized Django Admin dashboard to manage menu items, orders, and bookings.

### 💳 Payment Integration
- **PhonePe Gateway:** Successfully integrated the PhonePe Payment Gateway API in **Test/Sandbox Mode**.
- **Secure Checkout:** Simulates real-world UPI transactions securely, allowing users to experience a complete end-to-end payment flow without real money deductions.
### 🎨 UI/UX
- **Responsive Design:** Optimized for both desktop and mobile devices.
- **Custom Styling:** Clean, modern interface using HTML5, CSS3, and Django Templates.

---

## 🛠️ Tech Stack

- **Backend:** Python, Django 4.2
- **Frontend:** HTML5, CSS3, JavaScript, Django Templates
- **Database:** SQLite (Development)
- **Deployment:** PythonAnywhere

---

## 🚀 Installation & Setup

Follow these steps to run the project locally:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Divyu-codes/tasty-restaurant.git
   cd tasty-restaurant

2. Create a virtual environment and activate it:
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate

3. Install dependencies:
pip install -r requirements.txt

4. Apply migrations and create superuser:
python manage.py migrate
python manage.py createsuperuser

5. Run the development server:
python manage.py runserver

Open your browser and navigate to http://127.0.0.1:8000/