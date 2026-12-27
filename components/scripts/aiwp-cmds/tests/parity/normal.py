"""What two runs of the same thing never share, written the same way: shas, dates and times of the run, the names of
temporary folders, the id of the session, the process that holds a lock of the merges, and, only for a scenario that
says so, the free ports a program picked and the processes it started, or, with the Docker of the machine, the random
names the suites give its stacks and the progress Docker prints, in the order its parallel work ends.
Everything else stays as it is, so everything else that differs is a difference."""

import re
from datetime import date, datetime, timedelta

HEX = re.compile(r'(?<![0-9A-Za-z])[0-9a-f]{7,64}(?![0-9A-Za-z])')
# The hash of a branch that names its execution record (12 hex, no git object), where it stands: a folder of the logs,
# the id of the record, the first line of the marker. Now and then it has digits alone, which nothing else tells.
RECORD = re.compile(
    r'(?<=\.work/logs/)[0-9a-f]{12}(?![0-9A-Za-z])|(?<="id": ")[0-9a-f]{12}(?=")|\A[0-9a-f]{12}(?=\nbranch: )'
)
STAMP = re.compile(r'(?<!\d)20\d{6}-\d{6}(?!\d)')
CLOCK = re.compile(r'(?<![\d:])\d{2}:\d{2}:\d{2}(?![\d:])')
DURATION = re.compile(r'("(?:duration|seconds)": )\d+(?:\.\d+)?')
EPOCH = re.compile(r'(?<![\d.])1\d{9}(?:\.\d+)?(?![\d.])')
KEY = re.compile(r'(?<![0-9A-Za-z])[0-9A-F]{40}(?![0-9A-Za-z])')
PROCESS = re.compile(r'("(?:pid|token)": "?)\d+')
LOCK = re.compile(r'(?m)^pid=\d+(?= (?:host=\S* )?session=)')
PORT = re.compile(r'(?<![\d.])(?:3[2-9]\d{3}|[45]\d{4}|6[0-5]\d{3})(?![\d.])')
TEMPORARY = re.compile(r'<tmp>/([^/\s"\']*?)([.-])[A-Za-z0-9_]{6,12}(?=[/\s"\':,)\]]|$)')
# The names the suites draw for a real stack, a tool and a work: aiwpt<8 hex>, acme-t<8 hex>, acmet<8 hex>, t<8 hex>.
DRAWN = re.compile(r'(?<![0-9A-Za-z])((?:aiwp|acme-?)?t)[0-9a-f]{8}(?![0-9A-Za-z])')
# What a build prints (its steps, numbered as they start, and what the cache already had) and what compose does.
BUILT = re.compile(r'(?m)(?:^#\d+ [^\n]*(?:\n+|\Z))+')
IMAGE = re.compile(r'(?m)^(#\d+) (naming to \S+|ERROR.*)')
COMPOSED = re.compile(r'(?m)(?:^ (?:(?:Container|Network|Volume|Image) \S+ +\w+|\S+ +Built)(?:\n|\Z))+')
ZONE = r'(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?: ?(?:Z|[+-]\d{2}:?\d{2}))?)?'


class Normal:
    """The rewriting of the texts of one run."""

    def __init__(self, places=(), shas=(), start=None, end=None, session='', ports=False, docker=False):
        """places: (path, label) pairs, the longest path replaced first; shas: the objects known, so an abbreviation
        made of digits alone is told from a number; start, end: the epoch seconds the run lasted, whose days (and the
        one on each side: another time zone) are the run's own dates; any other date is the fixture's and stays;
        docker: a scenario on the Docker of the machine."""
        self.places = sorted(((path, label) for path, label in places if path), key=lambda p: -len(p[0]))
        self.known = {sha[:7] for sha in shas}
        self.shas = sorted(shas)
        self.session, self.ports, self.docker = session, ports, docker
        self.window = (start - 86400, end + 86400) if start is not None and end is not None else None
        self.days = None
        if self.window:
            first, last = date.fromtimestamp(self.window[0]), date.fromtimestamp(self.window[1])
            days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
            shown = '|'.join(day.isoformat() for day in days)
            self.days = re.compile(rf'(?<!\d)(?:{shown}){ZONE}(?!\d)')
            short = '|'.join(day.strftime('%m%d') for day in days)
            listed = '|'.join(f'{day:%b} {day.day:>2}' for day in days)
            self.listed = re.compile(rf'(?<![A-Za-z])(?:{listed}) \d{{2}}:\d{{2}}(?![\d:])')
            self.group = re.compile(rf'(?<![A-Za-z0-9])agent_(?:{short})(?=-)')

    def sha(self, match):
        """<sha> for a word that is one: 40 or 64 digits, digits and letters mixed, or the start of a known object."""
        word = match.group(0)
        mixed = any(c.isdigit() for c in word) and any(c.isalpha() for c in word)
        if len(word) in (40, 64) or mixed:
            return '<sha>'
        if word[:7] in self.known and any(sha.startswith(word) for sha in self.shas):
            return '<sha>'
        return word

    def epoch(self, match):
        """<time> for a number of seconds inside the run."""
        return '<time>' if self.window[0] <= float(match.group(0)) <= self.window[1] else match.group(0)

    @staticmethod
    def of_docker(value):
        """The text with the names drawn written alike, a build as the images it named and its errors, sorted, and what
        compose did, sorted by resource, what it did to each one in its order."""
        value = DRAWN.sub(r'\1<random>', value)
        value = BUILT.sub(
            lambda found: ''.join(f'{said}\n' for said in sorted(said for _, said in {*IMAGE.findall(found[0])})), value
        )
        return COMPOSED.sub(
            lambda found: ''.join(
                f'{line}\n' for line in sorted(found[0].splitlines(), key=lambda line: line.split()[:-1])
            ),
            value,
        )

    def text(self, value):
        """The text with what the run made its own replaced."""
        if self.docker:
            value = self.of_docker(value)
        for path, label in self.places:
            value = value.replace(path, label)
        value = TEMPORARY.sub(r'<tmp>/\1\2<x>', value)
        if self.session:
            value = value.replace(self.session, '<session>')
        if self.window:
            value = self.days.sub('<date>', value)
            value = self.listed.sub('<date>', value)
            value = self.group.sub('agent_<day>', value)
            value = EPOCH.sub(self.epoch, value)
        value = STAMP.sub('<time>', value)
        value = CLOCK.sub('<time>', value)
        value = DURATION.sub(r'\1<seconds>', value)
        value = LOCK.sub('pid=<process>', value)
        value = HEX.sub(self.sha, RECORD.sub('<sha>', value))
        if self.ports:
            value = PROCESS.sub(r'\1<process>', PORT.sub('<port>', KEY.sub('<key>', value)))
        return value


def seconds_of(text):
    """The epoch seconds of an ISO time (used by the tests to name a run's days)."""
    return datetime.fromisoformat(text).timestamp()
