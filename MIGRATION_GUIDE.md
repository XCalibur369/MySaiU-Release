# Quick Start: Adding Multiple Instructors Support

## Step 1: Backup Your Database
Before making any changes, backup your current database file.

## Step 2: Run the Migration
Open PowerShell in the Beta folder and run:

```powershell
python migrations/add_multiple_instructors.py
```

Expected output:
```
Starting multiple instructors migration...
Creating course_instructors table...
✓ course_instructors table created

Migrating existing instructor assignments...
  ✓ Migrated CS101 -> instructor 1
  ✓ Migrated MATH201 -> instructor 2
  ...

✓ Migration complete! Migrated X instructor assignments
```

## Step 3: Test the Application
1. Start your Flask application
2. Login as admin
3. Go to "Create Course"
4. You should now see a multi-select dropdown for instructors
5. Create a test course with 2-3 instructors
6. Login as each instructor and verify they can all see the course

## Step 4: Verify Everything Works
- [ ] Multiple instructors can be selected when creating a course
- [ ] All assigned instructors can see the course in their dashboard
- [ ] All assigned instructors can manage attendance
- [ ] Course details show all instructors
- [ ] Existing courses still work correctly

## If Something Goes Wrong
To rollback the migration:
```powershell
python migrations/add_multiple_instructors.py rollback
```

Then restore your database backup.

## Need Help?
Check `MULTIPLE_INSTRUCTORS_IMPLEMENTATION.md` for detailed documentation.
