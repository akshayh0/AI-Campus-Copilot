from app import create_app
from models import db, User, Company, InterviewQuestion, Announcement, Wallet, Timetable
from werkzeug.security import generate_password_hash
from datetime import date, timedelta
import random

app = create_app()

def seed_data():
    with app.app_context():
        # Check if already seeded
        if User.query.filter_by(email='admin@college.edu').first():
            print("Database already seeded!")
            return

        print("Seeding database...")
        
        # 1. Users
        admin = User(name='Campus Admin', email='admin@college.edu', 
                    password=generate_password_hash('admin123'), role='admin')
                    
        student1 = User(name='Rahul Sharma', email='rahul@college.edu', 
                       password=generate_password_hash('password123'), role='student',
                       branch='Computer Science', semester=5)
                       
        student2 = User(name='Priya Patel', email='priya@college.edu', 
                       password=generate_password_hash('password123'), role='student',
                       branch='Information Technology', semester=5)
                       
        db.session.add_all([admin, student1, student2])
        db.session.commit()
        
        # 2. Wallets
        db.session.add(Wallet(user_id=student1.id, balance=1500.0))
        db.session.add(Wallet(user_id=student2.id, balance=500.0))
        
        # 3. Companies & Questions
        tcs = Company(name='TCS Digital', visit_date=date.today() + timedelta(days=5), 
                      eligibility_cgpa=7.0, ctc='7.5 LPA', 
                      description='Software Engineer role for full-stack developement.')
        
        google = Company(name='Google', visit_date=date.today() + timedelta(days=20), 
                      eligibility_cgpa=8.5, ctc='24 LPA', 
                      description='SWE role. Focus on DSA and System Design.')
                      
        db.session.add_all([tcs, google])
        db.session.commit()
        
        # Add questions
        db.session.add(InterviewQuestion(company_id=tcs.id, 
                                        question='What gets printed? \nprint(0.1 + 0.2 == 0.3)',
                                        answer='False. due to floating point precision.'))
        db.session.add(InterviewQuestion(company_id=google.id, 
                                        question='Design a distributed message queue.',
                                        answer='Use topics, partitions, and offset tracking.'))
                                        
        # 4. Announcements
        db.session.add(Announcement(title='Hackathon 2026 Registration', 
                                   content='Register for the upcoming hackathon by next week! Great prizes.',
                                   branch='All'))
        db.session.add(Announcement(title='CS Mid-Term Exam Schedule', 
                                   content='Mid-terms will commence from next Monday.',
                                   branch='Computer Science'))
                                   
        # 5. Timetable (Mock data for CS Sem 5)
        days = ['Monday', 'Tuesday', 'Wednesday']
        subjects = ['Database Systems', 'Operating Systems', 'Machine Learning', 'Computer Networks']
        times = ['09:00 AM - 10:00 AM', '10:00 AM - 11:00 AM', '11:15 AM - 12:15 PM']
        
        for day in days:
            for t in times:
                db.session.add(Timetable(branch='Computer Science', semester=5,
                                       day=day, subject=random.choice(subjects), time=t))
        
        db.session.commit()
        print("Seeding completed successfully!")

if __name__ == '__main__':
    seed_data()
