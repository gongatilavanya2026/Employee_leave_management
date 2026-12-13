import os
from dotenv import load_dotenv

load_dotenv()

import click
from app import create_app, db
from app.models import Employee

app = create_app()


@app.cli.command("seed")
@click.option("--reset-passwords", is_flag=True, help="Reset demo account passwords for local evaluation.")
def seed(reset_passwords):
    """Create demo Admin and Employee accounts for local evaluation."""
    accounts = [
        ("System Administrator", "admin@example.com", "Admin123!", "Admin"),
        ("Demo Employee", "employee@example.com", "Employee123!", "Employee"),
    ]
    for name, email, password, role in accounts:
        user = Employee.query.filter_by(email=email).first()
        if user is None:
            user = Employee(full_name=name, email=email, role=role, is_active=True)
            user.set_password(password)
            db.session.add(user)
            click.echo(f"Created {role}: {email}")
        elif reset_passwords:
            user.set_password(password)
            user.is_active = True
            user.role = role
            click.echo(f"Reset demo account: {email}")
        else:
            click.echo(f"Already exists: {email} (use --reset-passwords to reset demo password)")
    db.session.commit()
    click.echo("Demo account setup complete.")


@app.cli.command("init-db")
def init_db():
    """Create tables for a fresh local database (migrations are also supported)."""
    with app.app_context():
        db.create_all()
    click.echo("Database tables created.")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("API_PORT", "5000")), debug=False)
