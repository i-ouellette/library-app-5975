"""
Patron Routes - Patron status reporting
"""

from flask import Blueprint, render_template, request, flash
from library_service import get_patron_status_report

patron_bp = Blueprint('patron', __name__)

@patron_bp.route('/patron', methods=['GET', 'POST'])
def patron_status():
    """
    Show a simple form to look up patron status and display the report.
    """
    report = None
    patron_id = ''
    if request.method == 'POST':
        patron_id = request.form.get('patron_id', '').strip()
        if not patron_id:
            flash('Patron ID is required.', 'error')
        else:
            report = get_patron_status_report(patron_id)
            if report.get('status') != 'OK':
                flash(report.get('status', 'Unable to retrieve patron status.'), 'error')
    return render_template('patron_status.html', report=report, patron_id=patron_id)
