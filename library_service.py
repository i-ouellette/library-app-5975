"""
Library Service Module - Business Logic Functions
Contains all the core business logic for the Library Management System
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from database import (
    get_book_by_id, get_book_by_isbn, get_patron_borrow_count,
    insert_book, insert_borrow_record, update_book_availability,
    update_borrow_record_return_date, get_all_books
)
from database import get_patron_borrowed_books, get_db_connection

def add_book_to_catalog(title: str, author: str, isbn: str, total_copies: int) -> Tuple[bool, str]:
    """
    Add a new book to the catalog.
    Implements R1: Book Catalog Management
    
    Args:
        title: Book title (max 200 chars)
        author: Book author (max 100 chars)
        isbn: 13-digit ISBN
        total_copies: Number of copies (positive integer)
        
    Returns:
        tuple: (success: bool, message: str)
    """
    # Input validation
    if not title or not title.strip():
        return False, "Title is required."
    
    if len(title.strip()) > 200:
        return False, "Title must be less than 200 characters."
    
    if not author or not author.strip():
        return False, "Author is required."
    
    if len(author.strip()) > 100:
        return False, "Author must be less than 100 characters."
    
    if len(isbn) != 13 or not isbn.isdigit():
        return False, "ISBN must be exactly 13 digits."
    
    if not isinstance(total_copies, int) or total_copies <= 0:
        return False, "Total copies must be a positive integer."
    
    # Check for duplicate ISBN
    existing = get_book_by_isbn(isbn)
    if existing:
        return False, "A book with this ISBN already exists."
    
    # Insert new book
    success = insert_book(title.strip(), author.strip(), isbn, total_copies, total_copies)
    if success:
        return True, f'Book "{title.strip()}" has been successfully added to the catalog.'
    else:
        return False, "Database error occurred while adding the book."

def borrow_book_by_patron(patron_id: str, book_id: int) -> Tuple[bool, str]:
    """
    Allow a patron to borrow a book.
    Implements R3 as per requirements  
    
    Args:
        patron_id: 6-digit library card ID
        book_id: ID of the book to borrow
        
    Returns:
        tuple: (success: bool, message: str)
    """
    # Validate patron ID
    if not patron_id or not patron_id.isdigit() or len(patron_id) != 6:
        return False, "Invalid patron ID. Must be exactly 6 digits."
    
    # Check if book exists and is available
    book = get_book_by_id(book_id)
    if not book:
        return False, "Book not found."
    
    if book['available_copies'] <= 0:
        return False, "This book is currently not available."
    
    # Check patron's current borrowed books count
    current_borrowed = get_patron_borrow_count(patron_id)
    
    if current_borrowed >= 5:
        return False, "You have reached the maximum borrowing limit of 5 books."
    
    # Create borrow record
    borrow_date = datetime.now()
    due_date = borrow_date + timedelta(days=14)
    
    # Insert borrow record and update availability
    borrow_success = insert_borrow_record(patron_id, book_id, borrow_date, due_date)
    if not borrow_success:
        return False, "Database error occurred while creating borrow record."
    
    availability_success = update_book_availability(book_id, -1)
    if not availability_success:
        return False, "Database error occurred while updating book availability."
    
    return True, f'Successfully borrowed "{book["title"]}". Due date: {due_date.strftime("%Y-%m-%d")}.'

def return_book_by_patron(patron_id: str, book_id: int) -> Tuple[bool, str]:
    """
    Process book return by a patron.
    
    Implements R4: verifies the book was borrowed by the patron, updates availability,
    records the return date, and calculates any late fees owed.
    """
    # Validate patron ID
    if not patron_id or not patron_id.isdigit() or len(patron_id) != 6:
        return False, "Invalid patron ID. Must be exactly 6 digits."

    # Check if book exists
    book = get_book_by_id(book_id)
    if not book:
        return False, "Book not found."

    # Check if the patron currently has this book borrowed
    borrowed = get_patron_borrowed_books(patron_id)
    matched = None
    for rec in borrowed:
        if rec['book_id'] == book_id:
            matched = rec
            break

    if not matched:
        return False, "This patron does not currently have this book borrowed."

    # Update borrow record return date
    now = datetime.now()
    success = update_borrow_record_return_date(patron_id, book_id, now)
    if not success:
        return False, "Database error occurred while recording the return."

    # Update book availability (+1)
    avail_success = update_book_availability(book_id, 1)
    if not avail_success:
        return False, "Database error occurred while updating book availability."

    # Calculate late fee, if any
    fee_info = calculate_late_fee_for_book(patron_id, book_id)
    fee_amount = fee_info.get('fee_amount', 0.0)

    if fee_amount > 0:
        return True, f'Book "{book["title"]}" returned. Late fee owed: ${fee_amount:.2f}.'
    else:
        return True, f'Book "{book["title"]}" returned. No late fee owed.'

def calculate_late_fee_for_book(patron_id: str, book_id: int) -> Dict:
    """
    Calculate late fees for a specific book.
    
    Implements R5: uses borrowing due date and the rules:
      - Books due 14 days after borrowing
      - $0.50/day for first 7 days overdue
      - $1.00/day for each additional day after 7 days
      - Maximum $15.00 per book

    Returns dict with keys: fee_amount (float), days_overdue (int), status (str)
    """
    # Find the active borrow record for this patron & book
    borrowed = get_patron_borrowed_books(patron_id)
    record = None
    for rec in borrowed:
        if rec['book_id'] == book_id:
            record = rec
            break

    if not record:
        return {
            'fee_amount': 0.00,
            'days_overdue': 0,
            'status': 'No active borrow record for this patron/book.'
        }

    due_date = record['due_date']
    today = datetime.now()
    days_overdue = (today.date() - due_date.date()).days
    if days_overdue <= 0:
        return {
            'fee_amount': 0.00,
            'days_overdue': 0,
            'status': 'Not overdue'
        }

    # Calculate fee
    first_tier_days = min(days_overdue, 7)
    second_tier_days = max(0, days_overdue - 7)
    fee = first_tier_days * 0.5 + second_tier_days * 1.0
    if fee > 15.0:
        fee = 15.0

    return {
        'fee_amount': round(fee, 2),
        'days_overdue': days_overdue,
        'status': 'Overdue'
    }

def search_books_in_catalog(search_term: str, search_type: str) -> List[Dict]:
    """
    Search for books in the catalog.
    
    Implements R6: supports `title`, `author`, and `isbn` search types.
    - Partial, case-insensitive match for title and author
    - Exact match for ISBN
    Returns a list of book dicts matching the query.
    """
    if not search_term:
        return []

    search_term = search_term.strip()
    books = get_all_books()
    results = []

    stype = (search_type or '').lower()
    if stype == 'title':
        for b in books:
            if search_term.lower() in (b.get('title') or '').lower():
                results.append(b)
    elif stype == 'author':
        for b in books:
            if search_term.lower() in (b.get('author') or '').lower():
                results.append(b)
    elif stype == 'isbn':
        for b in books:
            if (b.get('isbn') or '') == search_term:
                results.append(b)
    else:
        # If unknown type, try title/author partial match
        for b in books:
            if (search_term.lower() in (b.get('title') or '').lower() or
                search_term.lower() in (b.get('author') or '').lower()):
                results.append(b)

    return results

def get_patron_status_report(patron_id: str) -> Dict:
    """
    Get status report for a patron.
    
    Implements R7: returns current borrowed books with due dates, total late fees,
    number of books currently borrowed, and borrowing history.
    """
    report = {
        'borrowed_books': [],
        'total_late_fees': 0.00,
        'borrowed_count': 0,
        'history': []
    }

    # Validate patron id
    if not patron_id or not patron_id.isdigit() or len(patron_id) != 6:
        report['status'] = 'Invalid patron ID'
        return report

    # Current borrowed books
    borrowed = get_patron_borrowed_books(patron_id)
    report['borrowed_books'] = borrowed
    report['borrowed_count'] = len(borrowed)

    # Sum late fees for current borrowed books
    total_fees = 0.0
    for rec in borrowed:
        fee = calculate_late_fee_for_book(patron_id, rec['book_id'])
        total_fees += fee.get('fee_amount', 0.0)

    report['total_late_fees'] = round(total_fees, 2)

    # Borrowing history (including returned items)
    conn = get_db_connection()
    cur = conn.execute('''
        SELECT br.*, b.title, b.author FROM borrow_records br
        JOIN books b ON br.book_id = b.id
        WHERE br.patron_id = ?
        ORDER BY br.borrow_date DESC
    ''', (patron_id,))
    rows = cur.fetchall()
    conn.close()

    history = []
    for r in rows:
        history.append({
            'book_id': r['book_id'],
            'title': r['title'],
            'author': r['author'],
            'borrow_date': datetime.fromisoformat(r['borrow_date']),
            'due_date': datetime.fromisoformat(r['due_date']),
            'return_date': datetime.fromisoformat(r['return_date']) if r['return_date'] else None
        })

    report['history'] = history
    report['status'] = 'OK'
    return report
