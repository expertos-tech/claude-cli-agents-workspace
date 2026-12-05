"""The dependency graph of the repos of projects/, direct and transitive, from each technology's own manifests crossed
only with the repos of the workspace (no register of its own): the order a promotion follows, and the projects that
join a promotion of the projects selected. Read only: it reads files, never git, never the network.

Usage: python3 -I scripts/flow-deps.py [--root <workspace>] [--json] [<project>...]
       python3 -I scripts/flow-deps.py --help

A repo depends on another repo of projects/ when one of its manifests names it:
  package.json         dependencies, devDependencies, peerDependencies, optionalDependencies: a package name another
                       repo's package.json declares, a file:/link:/portal: path, a git URL
  *.csproj, *.fsproj,  PackageReference (a PackageId, else AssemblyName, else the file name of another repo's project)
  *.vbproj             and ProjectReference (a path)
  pyproject.toml       [project] dependencies, optional-dependencies, [dependency-groups], [tool.poetry.*dependencies],
                       [tool.uv.sources]: a name another repo's [project] or [tool.poetry] declares, a path, a git URL
  requirements*.txt    a name, -e <path>, a path, name @ file:<path>, a git URL
  go.mod               require of a module another repo's go.mod declares; replace => <path>
  pom.xml              parent and dependency groupId:artifactId of another repo's pom.xml (or build.gradle group with
                       the root project's name)
  build.gradle(.kts)   "group:name:version" coordinates; settings.gradle(.kts) includeBuild <path>
  Cargo.toml           [*dependencies]: a crate another repo's [package] declares, path =, git =
  Dockerfile           FROM and COPY --from of an image another repo builds, by its full name (tag and digest left
                       out, docker.io/ and library/ dropped): the image: of a compose service with build:, an image a
                       build script or CI file tags (docker/podman build -t, docker tag; *.sh, Makefile, Jenkinsfile,
                       .gitlab-ci.yml, .github/workflows/*.yml...), or, on a registry host that is not a public one,
                       the path of the repo's origin URL (registry.example.com/acme/billing-sdk for
                       git@example.com:acme/billing-sdk.git, the longest such path). A public image (node:22, nginx,
                       ghcr.io/...) never matches a repo by its folder name.
  .gitmodules          a submodule: the repo at its path, else the repo whose origin URL is its url
A git URL matches the origin URL of a repo (read from its .git/config). A name two repos declare joins both, with a
note. A path resolves to the nearest repo at or above it. What resolves to the repo itself, or to nothing of
projects/, is not an edge. node_modules, vendor, hidden folders and the inside of a nested repo are never read: a
nested repo has manifests of its own.

The repos come from scripts/flow-projects.py (the layout of scripts/lib/projects.sh); a project is the top folder of
projects/, and it depends on another project when one of its repos depends on a repo of the other. Printed: the
edges with what makes each, the repos in topological order (dependencies first, ties by path), the same for the
projects, and with <project>... the closure: the projects named plus every project they depend on, directly or not,
each joined with its reason, in promotion order.

Exit codes: 0 printed; 1 a cycle among the repos or among the projects (named), or a project not in projects/;
2 usage error.
Examples:
  python3 -I scripts/flow-deps.py
  python3 -I scripts/flow-deps.py --json acme
"""

import heapq
import importlib.util
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
NOT_READ = ('node_modules', 'vendor')
NPM_MAPS = ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies')
LOCAL_PREFIXES = ('file:', 'link:', 'portal:')
BUILD_SCRIPTS = ('makefile', 'jenkinsfile', 'justfile', '.gitlab-ci.yml', 'azure-pipelines.yml')
DOCKER_HUB = ('docker.io', 'index.docker.io', 'registry-1.docker.io')
PUBLIC_REGISTRIES = DOCKER_HUB + ('ghcr.io', 'quay.io', 'gcr.io', 'mcr.microsoft.com', 'public.ecr.aws')
COMPOSE_FILES = ('compose.yaml', 'compose.yml', 'docker-compose.yaml', 'docker-compose.yml')
DOTNET_PROJECTS = ('.csproj', '.fsproj', '.vbproj')
PEP508_RE = re.compile(r'\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:@\s*(\S+))?')
GRADLE_COORD_RE = re.compile(r'[\'"]([A-Za-z0-9_.-]+):([A-Za-z0-9_.-]+)(?::[^\'"\s]*)?[\'"]')
GRADLE_GROUP_RE = re.compile(r'^\s*group\s*=\s*[\'"]([^\'"]+)[\'"]', re.MULTILINE)
GRADLE_NAME_RE = re.compile(r'rootProject\.name\s*=\s*[\'"]([^\'"]+)[\'"]')
GRADLE_INCLUDE_RE = re.compile(r'includeBuild\s*\(?\s*[\'"]([^\'"]+)[\'"]')
FROM_RE = re.compile(r'\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?\s*', re.IGNORECASE)
COPY_FROM_RE = re.compile(r'\s*COPY\s.*--from=(\S+)', re.IGNORECASE)
BUILD_CMD_RE = re.compile(r'\b(?:docker|podman|buildah)\b.*\b(?:build|bud)\b')
BUILD_TAG_RE = re.compile(r'(?:^|\s)(?:-t|--tag)(?:\s+|=)["\']?([^\s"\';]+)')
DOCKER_TAG_RE = re.compile(r'\b(?:docker|podman)\s+(?:image\s+)?tag\s+\S+\s+["\']?([^\s"\';]+)')
TOML_TABLE_RE = re.compile(r'\[\[?\s*([^\]]+?)\s*\]\]?')
TOML_STRING_RE = re.compile(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'')
TOML_PAIR_RE = re.compile(r'([A-Za-z0-9_.-]+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|\'([^\']*)\')')


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fp = load_sibling('flow-projects.py')
gf = fp.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE


# ----- names -----


def norm_url(url):
    """A git URL reduced to host/path, lower case, so the forms of one remote compare equal; None when it is not one."""
    url = url.strip()
    for prefix in ('git+', 'github:'):
        if url.startswith(prefix):
            url = ('github.com/' if prefix == 'github:' else '') + url[len(prefix) :]
    match = re.fullmatch(r'(?:[a-z]+://)?(?:[^@/]+@)?([^/:]+)[:/](.+)', url)
    if not match:
        return None
    path = match[2].split('#')[0].split('@')[0].rstrip('/')
    path = path[:-4] if path.endswith('.git') else path
    return f'{match[1].lower()}/{path.lower()}'


def key(ecosystem, name):
    """The key of a package name in its ecosystem, normalized the way the ecosystem compares names."""
    if ecosystem == 'pypi':
        name = re.sub(r'[-_.]+', '-', name).lower()
    elif ecosystem == 'nuget':
        name = name.lower()
    elif ecosystem == 'cargo':
        name = name.lower().replace('_', '-')
    return f'{ecosystem}:{name}'


def image_name(reference):
    """The full name of an image reference, lower case, tag and digest left out, docker.io/ and library/ dropped
    (nginx:1.27 and docker.io/library/nginx are nginx); None when it holds a variable."""
    head, _, last = reference.strip().strip('\'"').split('@')[0].lower().rpartition('/')
    parts = [p for p in head.split('/') if p] + [last.split(':')[0]]
    if any('$' in p or '{' in p for p in parts) or not parts[-1]:
        return None
    parts = parts[1:] if len(parts) > 1 and parts[0] in DOCKER_HUB else parts
    return '/'.join(parts[1:] if len(parts) == 2 and parts[0] == 'library' else parts)


def registry_path(name):
    """The path of an image name on a registry host that is not a public one (registry.example.com/acme/x ->
    acme/x), or None: no host (Docker Hub) or a public registry."""
    host, _, path = name.partition('/')
    private = path and ('.' in host or ':' in host or host == 'localhost') and host not in PUBLIC_REGISTRIES
    return path if private else None


class Manifest:
    """What one repo's manifests declare (provides: keys) and use (uses: (kind, value, via))."""

    def __init__(self, folder):
        """Starts empty for the repo in folder (absolute)."""
        self.folder, self.provides, self.uses, self.notes = folder, set(), [], []

    def use(self, kind, value, via):
        """Records a use: kind name (a key), path (absolute) or url (normalized)."""
        if value:
            self.uses.append((kind, value, via))

    def use_spec(self, base, value, via, ecosystem=None, name=None):
        """Records a version spec: a local path, a git URL, else the name in its ecosystem."""
        value = (value or '').strip()
        for prefix in LOCAL_PREFIXES:
            if value.startswith(prefix):
                self.use('path', local_path(base, value[len(prefix) :]), via)
                return
        if value.startswith(('.', '/')):
            self.use('path', local_path(base, value), via)
        elif value.startswith(('git+', 'git:', 'github:', 'ssh:')) or value.endswith('.git'):
            self.use('url', norm_url(value), via)
        elif name:
            self.use('name', key(ecosystem, name), via)


def local_path(base, value):
    """The absolute normalized path of value relative to the folder base (file:// URLs included)."""
    value = value[len('//') :] if value.startswith('//') else value
    return os.path.normpath(os.path.join(base, value.replace('\\', '/')))


# ----- the manifests -----


def read_text(path, manifest):
    """The text of a file, or None with a note when it cannot be read."""
    try:
        with open(path, encoding='utf-8-sig') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        manifest.notes.append(f'unreadable: {path}')
        return None


def read_package_json(path, text, m):
    """package.json: its name, and the packages, paths and URLs of its dependency maps."""
    try:
        data = json.loads(text)
    except ValueError:
        m.notes.append(f'not JSON: {path}')
        return
    if not isinstance(data, dict):
        return
    if isinstance(data.get('name'), str):
        m.provides.add(key('npm', data['name']))
    base, via = os.path.dirname(path), os.path.basename(path)
    for field in NPM_MAPS:
        entries = data.get(field)
        for name, spec in sorted(entries.items()) if isinstance(entries, dict) else []:
            spec = str(spec)
            if spec.startswith('npm:'):
                name = spec[4:].rsplit('@', 1)[0] or name
            m.use_spec(base, spec, f'{via}: {name}', 'npm', name)


def xml_root(path, text, m):
    """The parsed XML root with namespaces stripped from the tags, or None with a note."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        m.notes.append(f'not XML: {path}')
        return None
    for element in root.iter():
        if isinstance(element.tag, str) and '}' in element.tag:
            element.tag = element.tag.split('}', 1)[1]
    return root


def read_dotnet(path, text, m):
    """A .NET project: the package it is (PackageId, AssemblyName or file name), its PackageReference and
    ProjectReference."""
    root = xml_root(path, text, m)
    if root is None:
        return
    own = (
        root.findtext('.//PackageId') or root.findtext('.//AssemblyName') or os.path.splitext(os.path.basename(path))[0]
    )
    m.provides.add(key('nuget', own.strip()))
    base, via = os.path.dirname(path), os.path.basename(path)
    for element in root.iter('PackageReference'):
        name = element.get('Include')
        if name:
            m.use('name', key('nuget', name), f'{via}: {name}')
    for element in root.iter('ProjectReference'):
        if element.get('Include'):
            m.use('path', local_path(base, element.get('Include')), f'{via}: {element.get("Include")}')


def read_pom(path, text, m):
    """pom.xml: its groupId:artifactId, its parent and dependencies."""
    root = xml_root(path, text, m)
    if root is None:
        return
    group = root.findtext('groupId') or root.findtext('parent/groupId')
    artifact = root.findtext('artifactId')
    if group and artifact:
        m.provides.add(key('maven', f'{group.strip()}:{artifact.strip()}'))
    via = os.path.basename(path)
    for element in [root.find('parent')] + list(root.iter('dependency')):
        if element is None:
            continue
        group, artifact = element.findtext('groupId'), element.findtext('artifactId')
        if group and artifact:
            coordinate = f'{group.strip()}:{artifact.strip()}'
            m.use('name', key('maven', coordinate), f'{via}: {coordinate}')


def read_gradle(path, text, m):
    """build.gradle(.kts): the group with the root project's name, and its coordinates; settings.gradle(.kts): its
    includeBuild paths."""
    base, via = os.path.dirname(path), os.path.basename(path)
    if via.startswith('settings.gradle'):
        for include in GRADLE_INCLUDE_RE.findall(text):
            m.use('path', local_path(base, include), f'{via}: includeBuild {include}')
        return
    group = GRADLE_GROUP_RE.search(text)
    if group:
        name = os.path.basename(base)
        for settings in ('settings.gradle', 'settings.gradle.kts'):
            found = os.path.join(base, settings)
            if os.path.isfile(found):
                named = GRADLE_NAME_RE.search(read_text(found, m) or '')
                name = named[1] if named else name
        m.provides.add(key('maven', f'{group[1]}:{name}'))
    for group_id, artifact in GRADLE_COORD_RE.findall(text):
        m.use('name', key('maven', f'{group_id}:{artifact}'), f'{via}: {group_id}:{artifact}')


def toml_strip_comment(line):
    """The line without its # comment (a # inside a string is kept)."""
    quote = None
    for index, char in enumerate(line):
        if quote:
            quote = None if char == quote else quote
        elif char in '"\'':
            quote = char
        elif char == '#':
            return line[:index]
    return line


def toml_open(value):
    """True while a value's brackets and braces are not closed (strings left out)."""
    bare = TOML_STRING_RE.sub('', value)
    return bare.count('[') + bare.count('{') > bare.count(']') + bare.count('}')


def toml_tables(text):
    """The tables of a TOML text: {table name: {key: raw value}}, the root table ''; enough of TOML for the dependency
    tables of pyproject.toml and Cargo.toml (strings, arrays, inline tables, multi-line arrays)."""
    tables, current, pending, buffer = {'': {}}, '', None, ''
    for raw in text.splitlines():
        line = toml_strip_comment(raw).strip()
        if pending is not None:
            buffer += ' ' + line
            if not toml_open(buffer):
                tables[current][pending], pending = buffer, None
            continue
        header = TOML_TABLE_RE.fullmatch(line)
        if header:
            current = re.sub(r'["\']', '', header[1])
            tables.setdefault(current, {})
            continue
        name, sep, value = line.partition('=')
        if not sep:
            continue
        name, value = name.strip().strip('"\''), value.strip()
        if toml_open(value):
            pending, buffer = name, value
        else:
            tables[current][name] = value
    return tables


def toml_string(value):
    """The string a raw TOML value holds, or None."""
    match = TOML_STRING_RE.fullmatch(value.strip()) if value else None
    return (match[1] if match[1] is not None else match[2]) if match else None


def toml_array(value):
    """The strings of a raw TOML array, inline tables in it left out."""
    bare = re.sub(r'\{[^}]*\}', '', value or '')
    return [a if a else b for a, b in TOML_STRING_RE.findall(bare)]


def toml_inline(value):
    """The string fields of a raw TOML inline table."""
    return {k: a if a else b for k, a, b in TOML_PAIR_RE.findall(value or '')} if value.startswith('{') else {}


def use_pep508(m, base, requirement, via):
    """Records a PEP 508 requirement: its name, or the path or URL after @."""
    match = PEP508_RE.match(requirement)
    if not match:
        return
    name, target = match[1], match[2]
    if target and target.startswith('file:'):
        m.use('path', local_path(base, target[len('file:') :]), f'{via}: {name}')
    elif target:
        m.use('url', norm_url(target), f'{via}: {name}')
    else:
        m.use('name', key('pypi', name), f'{via}: {name}')


def read_pyproject(path, text, m):
    """pyproject.toml: its name ([project] or [tool.poetry]) and its dependencies."""
    tables = toml_tables(text)
    base, via = os.path.dirname(path), os.path.basename(path)
    for table in ('project', 'tool.poetry'):
        name = toml_string(tables.get(table, {}).get('name'))
        if name:
            m.provides.add(key('pypi', name))
    arrays = [tables.get('project', {}).get('dependencies')]
    arrays += list(tables.get('project.optional-dependencies', {}).values())
    arrays += list(tables.get('dependency-groups', {}).values())
    for requirement in [r for array in arrays for r in toml_array(array)]:
        use_pep508(m, base, requirement, via)
    for table, entries in sorted(tables.items()):
        poetry = table.startswith('tool.poetry') and table.endswith('dependencies')
        if not poetry and table != 'tool.uv.sources':
            continue
        for name, value in sorted(entries.items()):
            if name == 'python':
                continue
            fields = toml_inline(value)
            if fields.get('path'):
                m.use('path', local_path(base, fields['path']), f'{via}: {name}')
            elif fields.get('git'):
                m.use('url', norm_url(fields['git']), f'{via}: {name}')
            elif poetry:
                m.use('name', key('pypi', name), f'{via}: {name}')


def read_requirements(path, text, m):
    """requirements*.txt: names, editable paths, paths and URLs."""
    base, via = os.path.dirname(path), os.path.basename(path)
    for raw in text.splitlines():
        line = raw.split(' #')[0].strip()
        if line.startswith(('-e ', '--editable ')):
            line = line.split(None, 1)[1].strip()
        elif line.startswith(('-', '#')) or not line:
            continue
        if re.match(r'[A-Za-z0-9][A-Za-z0-9._-]*\s*(\[[^\]]*\])?\s*@', line):
            use_pep508(m, base, line, via)
        elif line.startswith(('.', '/', 'file:')):
            m.use(
                'path', local_path(base, line[len('file:') :] if line.startswith('file:') else line), f'{via}: {line}'
            )
        elif line.startswith('git+') or '://' in line:
            m.use('url', norm_url(line), f'{via}: {line}')
        else:
            use_pep508(m, base, line, via)


def read_go_mod(path, text, m):
    """go.mod: its module, its requires and its replaces."""
    base, via = os.path.dirname(path), os.path.basename(path)
    block = None
    for raw in text.splitlines():
        line = raw.split('//')[0].strip()
        words = line.split()
        if not words:
            continue
        if words[0] in ('require', 'replace') and words[1:] == ['(']:
            block = words[0]
            continue
        if words == [')']:
            block = None
            continue
        verb = block
        if words[0] in ('module', 'require', 'replace'):
            verb, words = words[0], words[1:]
        if verb == 'module' and words:
            m.provides.add(key('go', words[0].strip('"')))
        elif verb == 'require' and words:
            m.use('name', key('go', words[0]), f'{via}: {words[0]}')
        elif verb == 'replace' and '=>' in words:
            target = words[words.index('=>') + 1 :]
            if target and target[0].startswith(('.', '/')):
                m.use('path', local_path(base, target[0]), f'{via}: replace {words[0]}')
            elif target:
                m.use('name', key('go', target[0]), f'{via}: replace {words[0]}')


def read_cargo(path, text, m):
    """Cargo.toml: its crate and its dependencies of every [*dependencies] table."""
    tables = toml_tables(text)
    base, via = os.path.dirname(path), os.path.basename(path)
    name = toml_string(tables.get('package', {}).get('name'))
    if name:
        m.provides.add(key('cargo', name))
    for table, entries in sorted(tables.items()):
        if not table.split('.')[-1].endswith('dependencies'):
            continue
        for crate, value in sorted(entries.items()):
            fields = toml_inline(value)
            crate = fields.get('package') or crate.split('.')[0]
            if fields.get('path'):
                m.use('path', local_path(base, fields['path']), f'{via}: {crate}')
            elif fields.get('git'):
                m.use('url', norm_url(fields['git']), f'{via}: {crate}')
            else:
                m.use('name', key('cargo', crate), f'{via}: {crate}')


def read_dockerfile(path, text, m):
    """A Dockerfile: the images of its FROM and COPY --from that are not its own stages."""
    via, stages = os.path.basename(path), set()
    for raw in text.splitlines():
        found = FROM_RE.fullmatch(raw)
        image = found[1] if found else None
        copied = COPY_FROM_RE.match(raw)
        if copied and not copied[1].isdigit():
            image = copied[1]
        if image and image.lower() not in stages:
            m.use('image', image_name(image), f'{via}: FROM {image}' if found else f'{via}: COPY --from={image}')
        if found and found[2]:
            stages.add(found[2].lower())


def read_compose(path, text, m):
    """A compose file: the image of each service that also has build:, an image this repo builds."""
    blocks, indent = [], None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        depth = len(line) - len(line.lstrip())
        if depth == 0:
            indent = 'services' if stripped == 'services:' else None
            continue
        if indent == 'services':
            indent = depth
        if indent is not None and indent != 'services' and depth == indent:
            blocks.append([])
        elif blocks and indent is not None:
            blocks[-1].append(stripped)
    for block in blocks:
        images = [line.split(':', 1)[1].strip().strip('\'"') for line in block if line.startswith('image:')]
        if images and any(line.startswith('build:') for line in block) and image_name(images[0]):
            m.provides.add(f'image:{image_name(images[0])}')


def read_build_script(path, text, m):
    """A build script or CI file: the images it tags (docker/podman build -t, docker tag), images this repo builds."""
    for line in re.sub(r'\\\r?\n', ' ', text).splitlines():
        names = (BUILD_TAG_RE.findall(line) if BUILD_CMD_RE.search(line) else []) + DOCKER_TAG_RE.findall(line)
        m.provides.update(f'image:{n}' for n in map(image_name, names) if n)


def read_gitmodules(path, text, m):
    """.gitmodules: each submodule's path and url."""
    base, current = os.path.dirname(path), {}
    for raw in text.splitlines() + ['[end]']:
        line = raw.strip()
        if line.startswith('['):
            if current.get('path'):
                m.use('submodule', (local_path(base, current['path']), norm_url(current.get('url', ''))), '.gitmodules')
            current = {}
            continue
        name, sep, value = line.partition('=')
        if sep:
            current[name.strip()] = value.strip()


def reader_for(name):
    """The reader of a manifest file name, or None when it is not one."""
    lower = name.lower()
    if name == 'package.json':
        return read_package_json
    if lower.endswith(DOTNET_PROJECTS):
        return read_dotnet
    if name == 'pom.xml':
        return read_pom
    if name.startswith(('build.gradle', 'settings.gradle')):
        return read_gradle
    if name == 'pyproject.toml':
        return read_pyproject
    if lower.startswith('requirements') and lower.endswith('.txt'):
        return read_requirements
    if name == 'go.mod':
        return read_go_mod
    if name == 'Cargo.toml':
        return read_cargo
    if lower == 'dockerfile' or lower.startswith('dockerfile.') or lower.endswith('.dockerfile'):
        return read_dockerfile
    if name in COMPOSE_FILES:
        return read_compose
    if lower in BUILD_SCRIPTS or lower.endswith(('.sh', '.bash', '.mk')):
        return read_build_script
    return None


def read_file(path):
    """The text of a small file of git's own."""
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def origin_url(folder):
    """The normalized url of the remote origin of the repo in folder, read from its git config, or None."""
    git = os.path.join(folder, '.git')
    try:
        if os.path.isfile(git):
            line = read_file(git).strip()
            git = os.path.join(folder, line[len('gitdir:') :].strip()) if line.startswith('gitdir:') else git
            common = os.path.join(git, 'commondir')
            git = os.path.join(git, read_file(common).strip()) if os.path.isfile(common) else git
        text = read_file(os.path.join(git, 'config'))
    except (OSError, UnicodeDecodeError):
        return None
    section = re.search(r'\[remote "origin"\]([^\[]*)', text)
    url = re.search(r'^\s*url\s*=\s*(\S+)', section[1], re.MULTILINE) if section else None
    return norm_url(url[1]) if url else None


def scan_repo(folder):
    """The Manifest of the repo in folder: every manifest below it, nested repos, hidden folders, node_modules and
    vendor left out (but .github/workflows); its origin URL and that URL's path (for its images) as what it provides
    too."""
    m = Manifest(folder)
    url = origin_url(folder)
    if url:
        m.provides.update((f'url:{url}', f'origin-path:{url.split("/", 1)[1]}'))
    workflows = os.path.join(folder, '.github', 'workflows')
    for name in sorted(os.listdir(workflows)) if os.path.isdir(workflows) else []:
        if name.endswith(('.yml', '.yaml')):
            read_build_script(os.path.join(workflows, name), read_text(os.path.join(workflows, name), m) or '', m)
    gitmodules = os.path.join(folder, '.gitmodules')
    if os.path.isfile(gitmodules):
        read_gitmodules(gitmodules, read_text(gitmodules, m) or '', m)
    for current, folders, files in os.walk(folder):
        folders[:] = sorted(
            f
            for f in folders
            if not f.startswith('.') and f not in NOT_READ and not os.path.exists(os.path.join(current, f, '.git'))
        )
        for name in sorted(files):
            read = reader_for(name)
            if read:
                path = os.path.join(current, name)
                text = read_text(path, m)
                if text is not None:
                    read(path, text, m)
    return m


# ----- the graph -----


def build_graph(root):
    """The graph: {repo: {dependency repo: sorted reasons}}, the notes, and the repos; reasons are what makes each
    edge (the manifest and the name)."""
    repos = fp.find_repos(root)
    manifests = {r: scan_repo(os.path.join(root, r)) for r in repos}
    providers = {}
    for repo, m in manifests.items():
        for provided in m.provides:
            providers.setdefault(provided, set()).add(repo)
    graph, notes = {r: {} for r in repos}, set()
    for repo, m in manifests.items():
        notes.update(f'{repo}: {n}' for n in m.notes)
        for kind, value, via in m.uses:
            found = [t for t in targets(root, repos, providers, kind, value) if t != repo]
            if kind in ('name', 'image') and len(found) > 1:
                notes.add(f'{value} is declared by {", ".join(found)}: {repo} depends on all of them')
            for target in found:
                graph[repo].setdefault(target, set()).add(via)
    return {r: {t: sorted(v) for t, v in d.items()} for r, d in graph.items()}, sorted(notes), repos


def targets(root, repos, providers, kind, value):
    """The repos a use points at."""
    if kind == 'name':
        return sorted(providers.get(value, ()))
    if kind == 'url':
        return sorted(providers.get(f'url:{value}', ()))
    if kind == 'image':
        return sorted(providers.get(f'image:{value}', ())) or image_by_origin(providers, value)
    if kind == 'submodule':
        path, url = value
        relative = os.path.relpath(path, root).replace(os.sep, '/')
        return [relative] if relative in repos else sorted(providers.get(f'url:{url}', ()))
    found = repo_at(root, repos, value)
    return [found] if found else []


def image_by_origin(providers, name):
    """The repos whose origin URL's path is the longest one (two parts at least) the image's path starts with, on a
    registry host that is not a public one; else none."""
    parts = (registry_path(name) or '').split('/')
    for size in range(len(parts), 1, -1):
        found = providers.get(f'origin-path:{"/".join(parts[:size])}')
        if found:
            return sorted(found)
    return []


def repo_at(root, repos, path):
    """The repo an absolute path belongs to, or None when it is outside projects/ or in no repo."""
    relative = os.path.relpath(path, root).replace(os.sep, '/')
    return fp.repo_of(relative, repos) if relative.startswith('projects/') else None


def topological(nodes, edges):
    """The nodes, dependencies first, ties by name; raises Refused naming a cycle. edges: {node: dependencies}."""
    waiting = {n: set(edges.get(n, ())) & set(nodes) for n in nodes}
    users = {n: [] for n in nodes}
    for node, deps in waiting.items():
        for dep in deps:
            users[dep].append(node)
    ready = [n for n in nodes if not waiting[n]]
    heapq.heapify(ready)
    order = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for user in users[node]:
            waiting[user].discard(node)
            if not waiting[user]:
                heapq.heappush(ready, user)
    if len(order) < len(nodes):
        raise Refused(f'a cycle: {" -> ".join(find_cycle(waiting))}')
    return order


def find_cycle(waiting):
    """One cycle among the nodes left with dependencies, from the smallest, following the smallest dependency."""
    node, path = min(n for n, deps in waiting.items() if deps), []
    while node not in path:
        path.append(node)
        node = min(waiting[node])
    return path[path.index(node) :] + [node]


def project_edges(graph):
    """{project: {project it depends on: sorted reasons}} from the repo graph."""
    edges = {}
    for repo, deps in graph.items():
        edges.setdefault(fp.project_of(repo), {})
        for dep, reasons in deps.items():
            if fp.project_of(dep) != fp.project_of(repo):
                bucket = edges[fp.project_of(repo)].setdefault(fp.project_of(dep), set())
                bucket.update(f'{repo} -> {dep} ({reason})' for reason in reasons)
    return {p: {d: sorted(r) for d, r in deps.items()} for p, deps in edges.items()}


def closure(selected, edges, order):
    """The projects selected plus every project they depend on, in order, and the joined ones with their reasons."""
    taken, todo, joined = set(selected), sorted(selected), {}
    while todo:
        project = todo.pop()
        for dep, reasons in sorted(edges.get(project, {}).items()):
            if dep not in selected:
                joined.setdefault(dep, set()).update(reasons)
            if dep not in taken:
                taken.add(dep)
                todo.append(dep)
    return [p for p in order if p in taken], [{'project': p, 'because': sorted(joined[p])} for p in sorted(joined)]


def analyze(root, names=()):
    """The whole result as a dict; raises Refused on a cycle or a project that is not in projects/."""
    graph, notes, repos = build_graph(root)
    projects = sorted({fp.project_of(r) for r in repos})
    unknown = sorted(set(names) - set(projects))
    if unknown:
        raise Refused(f'not a project of projects/: {", ".join(unknown)} (projects: {", ".join(projects) or "none"})')
    try:
        order = topological(repos, graph)
    except Refused as error:
        raise Refused(f'the repos depend on each other in {error}') from None
    edges = project_edges(graph)
    try:
        project_order = topological(projects, edges)
    except Refused as error:
        raise Refused(f'the projects depend on each other in {error}') from None
    result = {
        'repos': [{'repo': r, 'project': fp.project_of(r), 'depends_on': graph[r]} for r in repos],
        'order': order,
        'projects': [{'project': p, 'depends_on': edges.get(p, {})} for p in projects],
        'project_order': project_order,
        'notes': notes,
    }
    if names:
        result['selected'] = sorted(set(names))
        result['closure'], result['joined'] = closure(set(names), edges, project_order)
    return result


def readable(result):
    """The result as readable lines."""
    lines = ['dependencies (the manifests of each repo, crossed with projects/):']
    edges = [(r['repo'], d, why) for r in result['repos'] for d, why in sorted(r['depends_on'].items())]
    lines += [f'  {r} -> {d} ({"; ".join(why)})' for r, d, why in edges] or ['  none']
    lines.append('order of the repos (dependencies first):')
    lines += [f'  {i}. {r}' for i, r in enumerate(result['order'], 1)]
    lines.append(f'order of the projects: {", ".join(result["project_order"]) or "none"}')
    lines += [f'note: {n}' for n in result['notes']]
    if 'closure' in result:
        lines.append(f'selected: {", ".join(result["selected"])}')
        lines += [f'joins: {j["project"]} ({"; ".join(j["because"])})' for j in result['joined']] or ['joins: none']
        lines.append(f'promotion order: {", ".join(result["closure"])}')
    return lines


def main(argv=None):
    """Prints the graph; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    parser = Parser(prog='flow-deps.py', add_help=False)
    parser.add_argument('--root', default=os.path.dirname(HERE))
    parser.add_argument('--json', action='store_true')
    parser.add_argument('projects', nargs='*')
    try:
        args = parser.parse_args(argv)
        if not os.path.isdir(args.root):
            raise Usage(f'--root is not a folder: {args.root}')
        result = analyze(os.path.abspath(args.root), args.projects)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else '\n'.join(readable(result)))
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
