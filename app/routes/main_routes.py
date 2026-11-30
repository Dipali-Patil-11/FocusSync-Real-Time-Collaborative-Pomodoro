from flask import Blueprint, render_template, redirect, url_for, request, Response, current_app
from app.utilities.db import get_repository
from app.services.session_service import SessionService

main_bp = Blueprint('main', __name__)


def _base_url() -> str:
    configured = (current_app.config.get('PUBLIC_BASE_URL') or '').strip().rstrip('/')
    if configured:
        return configured
    return request.url_root.rstrip('/')


@main_bp.route('/')
def index():
    return render_template('index.html', canonical_url=f"{_base_url()}/")


@main_bp.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', canonical_url=f"{_base_url()}/dashboard")


@main_bp.route('/history')
def history():
    return render_template('history.html', canonical_url=f"{_base_url()}/history")


@main_bp.route('/session/<session_code>')
def session_page(session_code):
    repo = get_repository()
    session_service = SessionService(repo)
    state = session_service.get_session_state(session_code.upper())

    if not state:
        # Redirect to landing page with error flag
        return redirect(url_for('main.index', error='session_not_found', code=session_code))

    code = session_code.upper()
    return render_template('session.html', session_code=code, canonical_url=f"{_base_url()}/session/{code}")


@main_bp.route('/robots.txt')
def robots_txt():
    base = _base_url()
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /session/\n"
        "Disallow: /dashboard\n"
        "Disallow: /history\n"
        "Disallow: /api/\n"
        f"Sitemap: {base}/sitemap.xml\n"
    )
    return Response(content, mimetype='text/plain')


@main_bp.route('/sitemap.xml')
def sitemap_xml():
    base = _base_url()
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url>\n'
        f'    <loc>{base}/</loc>\n'
        '    <changefreq>weekly</changefreq>\n'
        '    <priority>1.0</priority>\n'
        '  </url>\n'
        '</urlset>\n'
    )
    return Response(xml, mimetype='application/xml')

