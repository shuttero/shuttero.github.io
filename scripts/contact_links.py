"""Contact-only additions to the existing localized static page shells.

Called before the builder's existing data-ru/data-en translation and URL rebase.
No runtime code, stylesheet, analytics, release state or legal text is changed.
"""
from urllib.parse import quote

PROJECT_CHANNELS = {'ru': 'https://t.me/Shuttero'}  # add an 'en' URL when the channel exists
GITHUB = 'https://github.com/shuttero'
RELEASES = GITHUB + '/Shuttero-Releases'
AUTHOR_TELEGRAM = 'https://t.me/khudoleisema'
THREADS = 'https://www.threads.com/@khudoleisema'
INSTAGRAM = 'https://www.instagram.com/khudoleisema'
SUPPORT_PROJECT = 'https://pay.cloudtips.ru/p/58881fe8'
SUPPORT_LEICA = 'https://pay.cloudtips.ru/p/9b489fe7'
EMAIL = 'vladislavovicsemen721@gmail.com'


def one(root, selector):
    matches = root.select(selector)
    if len(matches) != 1:
        raise ValueError(f'Shuttero contact integration: expected one {selector}, got {len(matches)}. Review the current page shell.')
    return matches[0]


def words(s, ru, en, **attrs):
    node = s.new_tag('span', attrs={'data-ru': ru, 'data-en': en, **attrs})
    node.string = ru
    return node


def link(s, href, ru, en, *, css=None, external=False):
    a = s.new_tag('a', href=href)
    if css:
        a['class'] = css
    if external:
        a['target'] = '_blank'
        a['rel'] = ['noopener', 'noreferrer']
    a.append(words(s, ru, en))
    return a


def set_label(s, a, ru, en):
    a.clear()
    a.append(words(s, ru, en))
    return a


def channel_links(s, *, detailed=False, css=None):
    """Use RU on both locales for now. When EN is added, select by existing locale machinery."""
    ru = 'Официальный Telegram Shuttero ↗'
    en = 'Official Shuttero Telegram (Russian) ↗'
    if detailed:
        ru = 'Новости и обновления — официальный Telegram Shuttero ↗'
        en = 'News and updates — official Shuttero Telegram (Russian) ↗'
    a = link(s, PROJECT_CHANNELS['ru'], ru, en, css=css, external=True)
    if 'en' not in PROJECT_CHANNELS:
        return [a]
    a['data-legal-language'] = 'ru'
    b = link(s, PROJECT_CHANNELS['en'], 'Официальный Telegram Shuttero (английский) ↗',
             'News and updates — official Shuttero Telegram ↗' if detailed else 'Official Shuttero Telegram ↗',
             css=css, external=True)
    b['data-legal-language'] = 'en'
    b['hidden'] = ''
    return [a, b]


def channel_note(s):
    p = s.new_tag('p', attrs={'class': 'small', 'data-contact-channel': ''})
    for a in channel_links(s, detailed=True, css='legal-inline'):
        p.append(a)
    return p


def group(s, ident, ru, en):
    """Reuse the existing footer and wrapping link-row styles."""
    nav = s.new_tag('nav', attrs={'class': 'social-links', 'aria-labelledby': ident})
    nav.append(words(s, ru, en, **{'class': 'small', 'id': ident}))
    row = s.new_tag('div', attrs={'class': 'legal-footer-nav'})
    nav.append(row)
    return nav, row


def existing_github(nav):
    return next((a for a in nav.select('a[href]') if a['href'].rstrip('/').lower() in
                 (GITHUB.lower(), 'https://github.com/shutterlab')), None)


def main_contacts(s):
    footer = one(s, 'footer.footer')
    contact = one(footer, '.footer-contact')
    author = one(contact, 'nav.social-links')
    policy = one(contact, '.legal-contact-policy')
    old_nav = one(footer, ':scope > .legal-footer-nav')
    journal = one(footer, 'a.footer-journal')
    author_label = one(author, 'span[data-i="contactAuthor"]')
    author_label.replace_with(words(s, 'Автор', 'Author', **{'class': 'small', 'id': 'contact-author'}))
    author.attrs.pop('aria-label', None)
    author['aria-labelledby'] = 'contact-author'
    # Preserve the three existing author links and their visual treatment.
    for prefix, destination in ((AUTHOR_TELEGRAM, AUTHOR_TELEGRAM), (THREADS, THREADS), (INSTAGRAM, INSTAGRAM)):
        candidates = [a for a in author.select('a[href]') if a['href'].split('?', 1)[0].rstrip('/') == prefix]
        if len(candidates) != 1:
            raise ValueError(f'Unexpected author link shell: {prefix}')
        candidates[0]['href'] = destination

    project, row = group(s, 'contact-project', 'Проект', 'Project')
    for a in channel_links(s):
        row.append(a)
    github = existing_github(old_nav)
    if github is None:
        github = link(s, GITHUB, 'GitHub ↗', 'GitHub ↗', external=True)
    else:
        github.extract()
        github['href'] = GITHUB
    row.append(github)
    row.append(link(s, RELEASES, 'GitHub Releases ↗', 'GitHub Releases ↗', external=True))
    journal.extract()
    journal.attrs.pop('class', None)
    row.append(journal)
    row.append(link(s, '#download', 'Скачать приложение', 'Download the app'))
    author.insert_before(project)

    support, row = group(s, 'contact-support', 'Поддержка', 'Support')
    row.append(link(s, SUPPORT_PROJECT, 'На развитие Shuttero ↗', 'Support Shuttero ↗', external=True))
    row.append(link(s, SUPPORT_LEICA, 'Автору на Leica ↗', 'A Leica for the author ↗', external=True))
    support_page = old_nav.select_one('a[data-page="support"]')
    if support_page is not None:
        support_page.extract()
        set_label(s, support_page, 'О поддержке', 'About support')
        row.append(support_page)
    # Leave any other existing navigation links untouched.
    if not old_nav.select('a[href]'):
        old_nav.decompose()
    policy.insert_before(support)

    feedback, row = group(s, 'contact-feedback', 'Обратная связь', 'Feedback')
    for subject, ru, en in (
        ('Shuttero: ошибка / bug report', 'Сообщить об ошибке', 'Report a bug'),
        ('Shuttero: предложение / feature request', 'Предложить улучшение', 'Suggest an improvement'),
    ):
        row.append(link(s, 'mailto:' + EMAIL + '?subject=' + quote(subject, safe=''), ru, en))
    row.append(link(s, 'mailto:' + EMAIL, EMAIL, EMAIL))
    policy.insert_before(feedback)

    # Add a small text link after the current official release link, not a second CTA.
    official = one(s, '#download #releaseOfficial')
    official.find_parent('p').insert_after(channel_note(s))


def other_footer(s, src):
    """Clarify the existing author link; do not touch the legal articles."""
    nav = s.select_one('footer .legal-footer-nav')
    if nav is None:
        return
    github = existing_github(nav)
    if github is not None:
        github['href'] = GITHUB
    for a in nav.select('a[href]'):
        if a['href'].rstrip('/') == AUTHOR_TELEGRAM:
            set_label(s, a, 'Telegram автора ↗', 'Author’s Telegram ↗')
    if src not in ('updates.html', 'support.html'):
        for a in channel_links(s):
            nav.append(a)


def add_contacts(s, src):
    """Integrate once per source shell; let build_site localize and rebase the links."""
    if s.select_one('[data-contact-channel], #contact-project') is not None:
        raise ValueError('Contact markup already exists: review the page shell before building.')
    if src == 'index.html':
        main_contacts(s)
        return
    other_footer(s, src)
    if src == 'updates.html':
        mast = one(s, '.journal-mast')
        intro = one(mast, 'p[data-j="intro"]')
        copy = s.new_tag('div')
        intro.wrap(copy)
        copy.append(channel_note(s))
    elif src == 'support.html':
        content = one(s, '.support-content')
        one(content, '.support-choices').insert_after(channel_note(s))
