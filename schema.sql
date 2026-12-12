DROP TABLE IF EXISTS ExpenseTags;
DROP TABLE IF EXISTS Expenses;
DROP TABLE IF EXISTS Tags;
DROP TABLE IF EXISTS PaymentMethods;
DROP TABLE IF EXISTS Categories;

--what kind of expense (food, rent, shopping, entertainment, etc.)
CREATE TABLE Categories (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

--how it was paid (cash, credit card, debit card, etc.)
CREATE TABLE PaymentMethods (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

--free form labels (work, essential, personal, recurring etc.)
CREATE TABLE Tags (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

--main table for expenses
CREATE TABLE Expenses (
    id                INTEGER PRIMARY KEY,
    expense_date      TEXT    NOT NULL,
    amount            REAL    NOT NULL,
    description       TEXT,
    category_id       INTEGER NOT NULL,
    payment_method_id INTEGER NOT NULL,
    FOREIGN KEY (category_id)       REFERENCES Categories(id),
    FOREIGN KEY (payment_method_id) REFERENCES PaymentMethods(id)
);

--many to many relationship between expenses and tags
CREATE TABLE ExpenseTags (
    expense_id INTEGER NOT NULL,
    tag_id     INTEGER NOT NULL,
    PRIMARY KEY (expense_id, tag_id),
    FOREIGN KEY (expense_id) REFERENCES Expenses(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id)     REFERENCES Tags(id)
);


--adding sample data into the database
INSERT INTO Categories (id, name) VALUES
    (1, 'Food'),
    (2, 'Rent'),
    (3, 'Transportation'),
    (4, 'Entertainment'),
    (5, 'Shopping'),
    (6, 'Utilities'),
    (7, 'Education');

INSERT INTO PaymentMethods (id, name) VALUES
    (1, 'Cash'),
    (2, 'Credit Card'),
    (3, 'Debit Card'),
    (4, 'Venmo');

INSERT INTO Tags (id, name) VALUES
    (1, 'Recurring'),
    (2, 'Work'),
    (3, 'Shared'),
    (4, 'Essential'),
    (5, 'Splurge');

INSERT INTO Expenses (id, expense_date, amount, description, category_id, payment_method_id) VALUES
    (1, '2026-09-01', 850.00, 'September rent', 2, 3),
    (2, '2026-09-03',  42.75, 'Groceries at Walmart', 1, 2),
    (3, '2026-09-20',  35.00, 'Concert tickets', 4, 4),
    (4, '2026-10-01', 850.00, 'October rent', 2, 3),
    (5, '2026-10-08',  89.99, 'New sneakers', 5, 2),
    (6, '2026-10-15',  24.00, 'Team dinner', 1, 1),
    (7, '2026-11-01', 850.00, 'November rent', 2, 3),
    (8, '2026-11-07',  60.00, 'Online course', 7, 2);

INSERT INTO ExpenseTags (expense_id, tag_id) VALUES
    (1, 1), (1, 4),
    (2, 4),
    (3, 5), (3, 3),
    (4, 1), (4, 4),
    (5, 5),
    (6, 2), (6, 3),
    (7, 1), (7, 4),
    (8, 2);

-- Report: date range filter (From / To date); also the expense list's ORDER BY date
CREATE INDEX idx_expenses_date     ON Expenses(expense_date);
-- Report: Category filter, and the "By Category" breakdown
CREATE INDEX idx_expenses_category ON Expenses(category_id);
-- Report: Payment method filter
CREATE INDEX idx_expenses_payment  ON Expenses(payment_method_id);
-- Report: Tag filter (the EXISTS subquery looks up ExpenseTags by tag_id)
CREATE INDEX idx_expensetags_tag   ON ExpenseTags(tag_id);