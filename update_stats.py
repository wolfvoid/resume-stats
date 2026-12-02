import json
import re
import subprocess
import shutil
from urllib.error import URLError
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROFILE = 'https://blog.csdn.net/qq_39480177'


def github(endpoint, *options):
    return json.loads(subprocess.check_output(['gh', 'api', *options, endpoint]))


def csdn_stats():
    request = Request(PROFILE, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urlopen(request, timeout=30) as response:
            html = response.read().decode('utf-8')
    except URLError:
        browser = shutil.which('google-chrome')
        if browser is None:
            raise
        html = subprocess.check_output([
            browser, '--headless', '--disable-gpu', '--disable-dev-shm-usage',
            '--virtual-time-budget=10000', '--dump-dom', PROFILE,
        ], text=True, timeout=60, stderr=subprocess.DEVNULL)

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
    output = ROOT / 'stats.tex'
    try:
        fans, views = csdn_stats()
        csdn_fans = exact_k((fans + 50) // 100 * 100)
        csdn_views = f'{views // 10000 * 10}k+'
        print('Read both CSDN profile counters.')
    except (URLError, KeyError, subprocess.SubprocessError) as error:
        previous = dict(re.findall(r'\\newcommand\{\\(CSDN\w+)\}\{([0-9.k+]+)\}', output.read_text()))
        csdn_fans, csdn_views = previous['CSDNFans'], previous['CSDNViews']
        print(f'::warning::CSDN unavailable ({error}). Keeping its last verified values.')
    followers = github('users/wolfvoid')['followers']
    pages = github('users/wolfvoid/repos?type=owner&per_page=100', '--paginate', '--slurp')
    stars = sum(repo['stargazers_count'] for page in pages for repo in page if not repo['fork'])
    macros = {
        'CSDNFans': csdn_fans,
        'CSDNViews': csdn_views,
        'GitHubFollowers': followers,
        'GitHubStars': stars,
    }
    output.write_text(''.join(
        f'\\newcommand{{\\{name}}}{{{value}}}\n' for name, value in macros.items()
    ), encoding='utf-8')


if __name__ == '__main__':
    main()
