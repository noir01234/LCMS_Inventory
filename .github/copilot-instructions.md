<!-- Library Circulation and Management System (LCMS) Instructions -->

## Project Overview
This is a Flask-based Library Circulation and Management System with MySQL backend.

**Key Features:**
- Staff/Admin authentication (no student login)
- Book and Student CRUD operations
- Circulation management (borrow/return with fines)
- Reports and dashboard
- Role-based access control

**Tech Stack:**
- Flask with SQLAlchemy ORM
- MySQL database
- Bootstrap for UI
- Flask-Login for authentication

## Progress Checklist

- [x] Verify that the copilot-instructions.md file in the .github directory is created.

- [x] Clarify Project Requirements
	<!-- Project requirements are clearly specified for LCMS -->

- [x] Scaffold the Project
	<!-- Created project structure, models, and initial routes -->

- [x] Customize the Project
	<!-- Implemented Flask routes, models, and professional templates -->

- [ ] Install Required Extensions
	<!-- Python and Flask extensions if needed -->

- [ ] Compile the Project
	<!-- Install dependencies and test setup -->

- [ ] Create and Run Task
	<!-- Setup Flask development server task -->

- [ ] Launch the Project
	<!-- Test the application -->

- [ ] Ensure Documentation is Complete
	<!-- Update README and finalize documentation -->

## Development Notes
- Use MySQL localhost connection (user=root, password='', database=library_db)
- Fine calculation: ₱10 per day overdue
- Bootstrap for clean, school-like design
- Modular blueprint structure