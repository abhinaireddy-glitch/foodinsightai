# Database Design

Database engine: SQLite
Database file: database/foodinsight.db

## Tables and Baseline Record Counts

| Table | Records |
|---|---:|
| foods | 87982 |
| nutrition | 170427 |
| nutrients | 477 |
| food_categories | 28 |
| measure_units | 123 |
| food_portions | 10678 |
| recipes | 10000 |
| allergens | 8 |
| recipe_allergens | 16449 |
| users | 0 |
| user_allergies | 0 |

Baseline total: 296172 records before demo accounts.

Consumer-facing foundation foods: 468
Indexed documents: 10468

## Relationships

- foods to nutrition: one-to-many
- nutrients to nutrition: logical one-to-many
- food_categories to foods: logical one-to-many
- foods to food_portions: one-to-many
- measure_units to food_portions: one-to-many
- recipes to allergens: many-to-many
- users to allergens: many-to-many

Junction tables:
recipe_allergens and user_allergies.

Some metadata relationships are logical rather
than enforced through declared foreign keys.

## Authentication Fields

The users table includes:

- user_id
- name
- email
- password_hash
- dietary_preference
- max_calories
- min_protein
- created_at

Email uniqueness is enforced through an index.
Passwords are stored as Argon2 hashes.

## Data Integrity

Primary keys, foreign keys, duplicate removal,
missing-value handling and indexes are used.

The database integrity check passed.
Foreign key violations: zero at validation.

## Database Responsibilities

- Dataset collection
- Data cleaning and preprocessing
- Database schema design
- Record loading
- SQL queries
- Allergen mapping
- Authentication migration
- Integrity testing
- Persistent user preference storage
