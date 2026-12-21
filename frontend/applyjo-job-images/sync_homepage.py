"""Regenerate the static homepage industry cards from the master taxonomy."""
import html
import re
from taxonomy import ROOT, load_taxonomy

PAGE = ROOT.parent / 'index.html'
DEFAULT_ICON = '<svg class="industry-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>'


def sync():
    source = PAGE.read_text(encoding='utf-8')
    pattern = r'(<div class="industries-grid">)(.*?)(\n\s*</div>\s*</div>\s*</section>)'
    matches = list(re.finditer(pattern, source, re.S))
    if len(matches) != 1:
        raise SystemExit('Expected exactly one existing industries-grid; index.html unchanged.')
    match = matches[0]
    old = match.group(2)
    icons = {}
    for article in re.findall(r'<article\b[^>]*>.*?</article>', old, re.S):
        title = re.search(r'<h3 class="industry-title">(.*?)</h3>', article, re.S)
        icon = re.search(r'<svg\b[^>]*>.*?</svg>', article, re.S)
        if title and icon:
            icons[html.unescape(title.group(1).strip())] = icon.group(0)
    cards = []
    for industry, niches in load_taxonomy().items():
        items = '\n'.join(f'                <li>{html.escape(niche)}</li>' for niche in niches)
        cards.append(f'''          <article class="industry-item">
            {icons.get(industry, DEFAULT_ICON)}
            <div class="industry-content">
              <h3 class="industry-title">{html.escape(industry)}</h3>
              <ul class="industry-niches" role="list">
{items}
              </ul>
            </div>
          </article>''')
    updated = source[:match.start(2)] + '\n' + '\n\n'.join(cards) + '\n' + source[match.end(2):]
    temp = PAGE.with_suffix('.html.tmp')
    temp.write_text(updated, encoding='utf-8')
    temp.replace(PAGE)
    print(f'Homepage synchronized: {len(cards)} industries.')


if __name__ == '__main__':
    sync()
