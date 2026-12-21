"""Run from frontend/applyjo-job-images or any directory. Non-destructive migration."""
import argparse
import json
import re
from pathlib import Path

# Candidate legacy niches, in preference order. Empty means new images required.
SOURCES = {
    'Software Development': ['Software Development'],
    'Artificial Intelligence & Data': ['Artificial Intelligence', 'Data Analytics'],
    'IT & Cloud Computing': ['IT Services', 'Cloud Computing'],
    'Cybersecurity': ['Cybersecurity'],
    'Networking & Telecommunications': ['Telecommunications'],
    'Electrical & Electronics Engineering': ['Electronics'],
    'Mechanical & Aerospace Engineering': [],
    'Civil & Structural Engineering': [],
    'Chemical & Industrial Engineering': [],
    'Manufacturing & Production': ['Consumer Product Manufacturing', 'Automotive Manufacturing', 'Metal Fabrication'],
    'Quality Control & Assurance': [],
    'Industrial Maintenance & Operations': ['Industrial Equipment', 'Machinery & Equipment'],
    'Construction & Skilled Trades': ['Commercial Construction', 'Residential Construction', 'Home Improvement'],
    'Real Estate & Property Management': ['Property Management', 'Real Estate Brokerage', 'Real Estate Development'],
    'Architecture & Design': ['Architecture & Engineering'],
    'Facility Maintenance': ['Facility Maintenance'],
    'Medical Services & Nursing': ['Medical Services', 'Home Healthcare', 'Senior Care'],
    'Dental Services': ['Dental Services'],
    'Mental Health Services': ['Mental Health Services'],
    'Veterinary Services': ['Veterinary Services'],
    'Healthcare Administration': ['Healthcare Administration'],
    'Pharmaceuticals & Biotechnology': ['Pharmaceuticals'],
    'Laboratory Science & Research': [],
    'Environmental Science': ['Environmental Services'],
    'Banking & Lending': ['Banking', 'Lending & Credit', 'Mortgage Services'],
    'Investments & Financial Planning': ['Investment Management', 'Financial Planning', 'Wealth Management'],
    'Insurance': ['Insurance'],
    'Accounting & Tax Services': ['Accounting & Bookkeeping', 'Tax Services'],
    'Business Management & Consulting': ['Business Management', 'Consulting'],
    'Human Resources & Recruiting': ['Human Resources & Recruiting'],
    'Customer Support': ['Customer Support'],
    'Office Administration': ['Office Administration'],
    'Sales & Business Development': [],
    'Marketing & Advertising': ['Marketing & Advertising'],
    'Account Management': [],
    'Legal Services': ['Legal Services'],
    'Government & Public Administration': [],
    'Public Safety & Security': [],
    'Retail & Store Operations': ['General Merchandise', 'Grocery & Supermarkets', 'Clothing & Apparel'],
    'E-commerce': ['E-commerce'],
    'Wholesale & Consumer Goods': ['Wholesale Distribution'],
    'Driving & Delivery Services': ['Delivery Services', 'Trucking & Freight'],
    'Warehousing & Supply Chain': ['Warehousing & Storage', 'Supply Chain Management'],
    'Aviation, Maritime & Rail': ['Aviation', 'Shipping & Maritime', 'Rail Transportation'],
    'Oil, Gas & Mining': ['Oil & Gas', 'Mining & Minerals'],
    'Electricity & Utilities': ['Electricity Generation', 'Water Utilities'],
    'Renewable Energy': ['Solar Energy', 'Wind Energy'],
    'Restaurants & Food Services': ['Restaurants & Food Services'],
    'Hotels & Tourism': ['Hotels & Lodging', 'Travel & Tourism'],
    'Events & Hospitality': ['Events & Conferences'],
    'Teaching & Instruction': [],
    'Higher Education': [],
    'Educational Administration': [],
    'Media & Entertainment': ['Media & Entertainment'],
    'Creative Arts & Design': [],
    'Sports, Fitness & Recreation': ['Sports & Recreation', 'Fitness & Wellness'],
}
URL_RE = re.compile(r'Direct image URL:\s*(https://images\.pexels\.com/[^\s<>)]+)')

def refs(path):
    result = {}
    if path.is_file():
        for url in URL_RE.findall(path.read_text(encoding='utf-8')):
            m = re.search(r'/photos/(\d+)/', url)
            if m:
                result.setdefault(m.group(1), url)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--apply', action='store_true', help='Write files; default is preview only')
    args = parser.parse_args()
    root = args.root.resolve()
    new_path = root / 'niches.new.json'
    old_path = root / 'niches.json'
    backup = root / 'niches.pre-migration.json'
    old = json.loads((backup if backup.exists() else old_path).read_text())
    new = json.loads(new_path.read_text())
    assert len(new) == 56 and len({i['industry'] for i in new}) == 16
    assert len({i['folder'] for i in new}) == 56 and {i['niche'] for i in new} == set(SOURCES)
    old_by_name = {i['niche']: i for i in old}
    report = []
    for item in new:
        name = item['niche']
        target = root / item['folder'] / 'images.md'
        existing = refs(target)
        chosen = dict(existing)
        pools = []
        for source in SOURCES[name]:
            if source in old_by_name:
                p = root / old_by_name[source]['folder'] / 'images.md'
                pools.append(list(refs(p).items()))
        # Round-robin sources for visual variety in combined niches.
        for k in range(max(map(len, pools), default=0)):
            for pool in pools:
                if k < len(pool) and len(chosen) < 5:
                    pid, url = pool[k]
                    chosen.setdefault(pid, url)
        # Never overwrite curated references, even if incomplete; report for manual review.
        if args.apply and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('# ' + name + '\n\n' + ''.join(f'Direct image URL: {u}\n\n' for u in chosen.values()), encoding='utf-8')
        count = len(existing) if target.exists() and existing else len(chosen)
        if target.exists():
            count = len(refs(target))
        report.append({'niche':name,'folder':item['folder'],'references':count,'needs_images':max(0,5-count),'candidate_sources':SOURCES[name]})
        print(f'{count}/5  {name}')
    if args.apply:
        if not backup.exists():
            backup.write_bytes(old_path.read_bytes())
        old_path.write_bytes(new_path.read_bytes())
        (root/'image_migration_report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(f"Complete: {sum(r['references']==5 for r in report)}/56; missing references: {sum(r['needs_images'] for r in report)}")
    print('Applied (old folders retained).' if args.apply else 'Preview only. Use --apply to write.')

if __name__ == '__main__':
    main()
