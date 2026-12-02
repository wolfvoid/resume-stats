import json
import re
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROFILE = 'https://blog.csdn.net/qq_39480177'


def github(endpoint, *options):
    return json.loads(subprocess.check_output(['gh', 'api', *options, endpoint]))


def csdn_stats():
    request = Request(PROFILE, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(request, timeout=30) as response:
        html = response.read().decode('utf-8')
    pairs = re.findall(
        r'<div\b[^>]*class="user-profile-statistics-num"[^>]*>\s*([\d,]+)\s*</div>\s*'
        r'<div\b[^>]*class="user-profile-statistics-name"[^>]*>\s*(粉丝|总访问量)\s*</div>',
        html,
    )
    stats = {label: int(number.replace(',', '')) for number, label in pairs}
    return stats['粉丝'], stats['总访问量']


def exact_k(count):
    return f'{count / 1000:.3f}'.rstrip('0').rstrip('.') + 'k'


def main():
    fans, views = csdn_stats()
    followers = github('users/wolfvoid')['followers']
    pages = github('users/wolfvoid/repos?type=owner&per_page=100', '--paginate', '--slurp')
    stars = sum(repo['stargazers_count'] for page in pages for repo in page if not repo['fork'])
    macros = {
        'CSDNFans': exact_k((fans + 50) // 100 * 100),
        'CSDNViews': f'{views // 10000 * 10}k+',
        'GitHubFollowers': followers,
        'GitHubStars': stars,
    }
    (ROOT / 'stats.tex').write_text(''.join(
        f'\\newcommand{{\\{name}}}{{{value}}}\n' for name, value in macros.items()
    ), encoding='utf-8')


if __name__ == '__main__':
    main()
