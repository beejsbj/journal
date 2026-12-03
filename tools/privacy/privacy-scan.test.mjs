import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkLicence, derivedIdentities, parseAllow, parsePatterns, run, scanDiff, scanLine, scanTree } from './privacy-scan.mjs'

// Fixtures are joined from pieces so this file never contains a personal-looking value itself
// (the last test scans this directory and must find nothing).
const MAC = ['', 'Users', 'practice-user', 'code'].join('/')
const LINUX = ['', 'home', 'practice-user', 'app'].join('/')
const WIN = ['C:', 'Users', 'practice-user', 'code'].join('\\')
const MOUNT = ['', 'mnt', 'practice-disk', 'work'].join('/')
const MAIL = ['practice.person', 'practice-mail.net'].join('@')
const CANARY = 'zq-canary-handle'

const scan = (line, options) => scanLine(line, 'a.md', 1, options)
const rules = (line, options) => scan(line, options).map(f => f.rule)

test('a home directory path on macOS, Linux or Windows is flagged, whoever it belongs to', () => {
  for (const path of [MAC, LINUX, WIN, WIN.replaceAll('\\', '\\\\')]) {
    assert.deepEqual(rules(`"cwd": "${path}"`), ['home-path'], path)
  }
})

test('placeholder users and URL routes are not flagged', () => {
  for (const line of [
    ['', 'Users', 'username', 'x'].join('/'), ['', 'home', 'runner', 'work'].join('/'), ['', 'home', 'node', 'app'].join('/'),
    ['', 'Users', '<you>', 'x'].join('/'), ['', 'home', '$USER'].join('/'), ['https://site.example', 'home', 'dashboard'].join('/'), ['localhost:3000', 'home', 'feed'].join('/'),
    ['C:', 'Users', 'Public', 'x'].join('\\'),
  ]) assert.deepEqual(rules(line), [], line)
})

test('a machine mount path is flagged; common generic ones are not', () => {
  assert.deepEqual(rules(`volume: ${MOUNT}:/data`), ['host-mount'])
  assert.deepEqual(rules('/media/hero.jpg /media/uploads/a.png'), []) // web asset paths
  for (const generic of ['/mnt/c/Users', '/mnt/data/x', '/mnt/shared', '/Volumes/Macintosh HD']) assert.deepEqual(rules(generic), [], generic)
})

test('an email address is flagged; noreply, example, ssh remotes, role aliases and asset names are not', () => {
  assert.deepEqual(rules(`Author: ${MAIL}`), ['email'])
  for (const line of [
    ['12345+someone', 'users.noreply.github.com'].join('@'), ['a', 'example.com'].join('@'), ['git', 'github.com:owner/repo.git'].join('@'),
    'icon@2x.png', 'react@18.2.0', ['noreply', 'anthropic.com'].join('@'), ['a.b', 'corp.invalid'].join('@'),
  ]) assert.deepEqual(rules(line), [], line)
})

test('the masked form we print is not itself a finding, so docs can quote it', () => {
  for (const f of [...scan(MAC), ...scan(MOUNT), ...scan(WIN)]) assert.deepEqual(rules(f.shown), [], f.shown)
})

test('output is masked: the matched value never appears in a finding\'s shown text', () => {
  for (const f of [...scan(MAC), ...scan(MAIL), ...scan(MOUNT)]) {
    assert.ok(!f.shown.includes('practice'), f.shown)
    assert.ok(f.shown.includes('***'))
  }
})

test('private patterns: a literal matches as a whole word, a /regex/ matches as written, comments are ignored', () => {
  const patterns = parsePatterns(`# my names\n${CANARY}\n/canary-host-\\d+/\n`)
  assert.deepEqual(rules(`user ${CANARY.toUpperCase()} wrote this`, { patterns }), ['private-list'])
  assert.deepEqual(rules('see canary-host-42', { patterns }), ['private-list'])
  assert.deepEqual(rules(`${CANARY}x and x${CANARY}`, { patterns }), [])
  assert.equal(scan(`name ${CANARY}`, { patterns })[0].shown, '[private pattern]')
})

test('an invalid pattern fails loudly and does not echo the entry', () => {
  assert.throws(() => parsePatterns('/(unclosed/'), error => error.message.includes('#1') && !error.message.includes('unclosed'))
})

test('derived identities come from the local machine, never in CI, and skip generic names and the repo owner', () => {
  const os = { userInfo: () => ({ username: 'practice-user' }), homedir: () => ['', 'home', 'practice-home'].join('/'), hostname: () => 'practice-box.local' }
  const names = env => derivedIdentities({ env, os, owner: 'Practice-Home' })
  assert.equal(names({}).length, 2) // user and hostname; the home dir name equals the owner login
  assert.equal(rules('ssh practice-box now', { patterns: names({}) })[0], 'derived')
  assert.deepEqual(rules('by practice-user, thanks', { patterns: names({}) }), []) // a login that is also a first name is not flagged in prose
  assert.deepEqual(rules(['ssh practice-user', 'box'].join('@'), { patterns: names({}) }), ['derived'])
  assert.deepEqual(names({ CI: 'true' }), [])
  assert.deepEqual(names({ GITHUB_ACTIONS: 'true' }), [])
  const generic = { userInfo: () => ({ username: 'admin' }), homedir: () => ['', 'home', 'admin'].join('/'), hostname: () => 'localhost' }
  assert.deepEqual(derivedIdentities({ env: {}, os: generic }), [])
})

test('exemptions: by rule, path glob and optional literal; unknown rules are rejected', () => {
  const allow = parseAllow(`# intentional\nemail docs/**\nhome-path fixtures/*.json ${MAC.split('/').slice(0, 3).join('/')}\n`)
  assert.deepEqual(scanLine(MAIL, 'docs/deep/page.md', 1, { allow }), [])
  assert.deepEqual(scanLine(MAIL, 'src/page.md', 1, { allow }).map(f => f.rule), ['email'])
  assert.deepEqual(scanLine(MAC, 'fixtures/a.json', 1, { allow }), [])
  assert.deepEqual(scanLine(MAC.replace('practice-user', 'someone-else'), 'fixtures/a.json', 1, { allow }).map(f => f.rule), ['home-path'])
  assert.throws(() => parseAllow('nonsense a.md'), /unknown rule/)
})

const diffOf = (file, removed, added) => [
  `diff --git a/${file} b/${file}`, `--- a/${file}`, `+++ b/${file}`, `@@ -4,${removed.length} +4,${added.length} @@`,
  ...removed.map(l => `-${l}`), ...added.map(l => `+${l}`), '',
].join('\n')

test('diff mode flags only added lines, with their new line numbers', () => {
  const found = scanDiff(diffOf('src/a.ts', [`old ${MAC}`], ['clean line', `new ${MAC}`]), {})
  assert.deepEqual(found.map(f => [f.file, f.line, f.rule]), [['src/a.ts', 5, 'home-path']])
  assert.deepEqual(scanDiff(diffOf('src/a.ts', [`old ${MAC}`], ['clean line']), {}), []) // removing a leak passes
})

test('lockfiles, licence texts and vendored files are not scanned', () => {
  for (const file of ['package-lock.json', 'bun.lock', 'node_modules/x/package.json', 'LICENSE', 'licenses/mit.txt', 'NOTICE']) {
    assert.deepEqual(scanDiff(diffOf(file, [], [`by ${MAIL}`]), {}), [], file)
  }
})

// ---- git-backed: tree mode, licence, the CLI ------------------------------------------------

const repo = files => {
  const dir = mkdtempSync(join(tmpdir(), 'privacy-'))
  const git = (...args) => execFileSync('git', args, { cwd: dir, stdio: 'pipe', encoding: 'utf8' })
  git('init', '-q', '-b', 'main')
  git('config', 'user.email', 'practice@example.com')
  git('config', 'user.name', 'practice')
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, name)), { recursive: true })
    writeFileSync(join(dir, name), text)
  }
  git('add', '-A')
  git('commit', '-qm', 'base')
  return { dir, git, cleanup: () => rmSync(dir, { recursive: true, force: true }) }
}
const LICENCE_TEXT = 'MIT License\n\nPermission is hereby granted, free of charge...\n'
const quiet = () => { const lines = []; return { log: line => lines.push(line), lines } }

test('tree mode scans tracked text files and skips binary ones', () => {
  const r = repo({ 'LICENSE': LICENCE_TEXT, 'README.md': `built in ${MAC}\n`, 'bin.dat': `\0${MAC}`, 'ok.md': 'nothing here\n' })
  try {
    assert.deepEqual(scanTree(r.dir, {}).map(f => `${f.file}:${f.line}`), ['README.md:1'])
  } finally { r.cleanup() }
})

test('licence: missing fails, empty fails, LICENSE, LICENSE.md and COPYING pass; a nested file does not count', () => {
  const none = repo({ 'README.md': 'x', 'docs/LICENSE': LICENCE_TEXT })
  const empty = repo({ 'LICENSE': '' })
  try {
    assert.equal(checkLicence(none.dir).ok, false)
    assert.match(checkLicence(none.dir).reason, /no LICENSE file/)
    assert.equal(checkLicence(empty.dir).ok, false)
  } finally { none.cleanup(); empty.cleanup() }
  for (const name of ['LICENSE', 'LICENSE.md', 'COPYING', 'LICENCE-MIT']) {
    const r = repo({ [name]: LICENCE_TEXT })
    try { assert.equal(checkLicence(r.dir).ok, true, name) } finally { r.cleanup() }
  }
})

test('run: a clean public repo passes; a leak or a missing licence each fail; a private repo is skipped', () => {
  const clean = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'hello\n' })
  const noLicence = repo({ 'README.md': 'hello\n' })
  const leaky = repo({ LICENSE: LICENCE_TEXT, 'README.md': `see ${MAIL}\n` })
  try {
    const env = { PRIVACY_PATTERNS_FILE: join(clean.dir, 'none') }
    assert.equal(run({ mode: 'tree', cwd: clean.dir, env, ...quiet() }), 0)
    assert.equal(run({ mode: 'tree', cwd: noLicence.dir, env, ...quiet() }), 1)
    const out = quiet()
    assert.equal(run({ mode: 'tree', cwd: leaky.dir, env, log: out.log }), 1)
    assert.ok(!out.lines.join('\n').includes('practice.person'), 'the log must not repeat the email')
    assert.equal(run({ mode: 'tree', cwd: noLicence.dir, env: { ...env, PRIVACY_REPO_PRIVATE: 'true' }, ...quiet() }), 0)
  } finally { clean.cleanup(); noLicence.cleanup(); leaky.cleanup() }
})

test('run in diff mode: the practice cases fail, the fixed case passes, a private pattern from the environment is honoured', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'hello\n' })
  const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
  const attempt = (name, text, extraEnv = {}) => {
    r.git('checkout', '-q', '-b', name, 'main')
    writeFileSync(join(r.dir, 'notes.md'), text)
    r.git('add', '-A'); r.git('commit', '-qm', name)
    const code = run({ mode: 'diff', cwd: r.dir, base: 'main', head: name, env: { ...env, ...extraEnv }, ...quiet() })
    r.git('checkout', '-q', 'main')
    return code
  }
  try {
    assert.equal(attempt('path', `cd ${MAC}\n`), 1)
    assert.equal(attempt('email', `mail ${MAIL}\n`), 1)
    assert.equal(attempt('username', `by ${CANARY}\n`), 0) // no private list: only the structural rules ran
    assert.equal(attempt('username-listed', `by ${CANARY}\n`, { PRIVACY_PATTERNS: CANARY }), 1)
    assert.equal(attempt('clean', 'just prose\n'), 0)
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'main', env: { PRIVACY_PATTERNS: '/(oops/' }, ...quiet() }), 2) // bad config fails closed
  } finally { r.cleanup() }
})

test('the scanner and its tests contain nothing the structural rules flag (the private list cannot be checked here)', () => {
  const here = dirname(fileURLToPath(import.meta.url))
  const r = repo({ LICENSE: LICENCE_TEXT })
  try {
    for (const file of ['privacy-scan.mjs', 'privacy-scan.test.mjs']) {
      writeFileSync(join(r.dir, file), readFileSync(join(here, file)))
    }
    r.git('add', '-A')
    assert.equal(scanTree(r.dir, {}).length, 0)
  } finally { r.cleanup() }
})

test('the allowlist literal must equal the whole match, so a longer name cannot ride on a short entry', () => {
  const allow = parseAllow(['home-path', 'Dockerfile', ['', 'home', 'appuser'].join('/')].join(' '))
  assert.deepEqual(scanLine(['', 'home', 'appuser'].join('/'), 'Dockerfile', 1, { allow }), [])
  assert.deepEqual(scanLine(['', 'home', 'appuser-two'].join('/'), 'Dockerfile', 1, { allow }).map(f => f.rule), ['home-path'])
})

test('a WSL home path (a Windows drive mounted under /mnt) is flagged', () => {
  assert.deepEqual(rules(['', 'mnt', 'c', 'Users', 'practice-user', 'code'].join('/')), ['home-path'])
})

test('source maps and svg files are scanned; only exact licence-type filenames are skipped', () => {
  for (const file of ['dist/app.js.map', 'public/logo.svg', 'license-check.js', 'notice-board.md']) {
    assert.equal(scanDiff(diffOf(file, [], [`at ${MAC}`]), {}).length, 1, file)
  }
  for (const file of ['LICENSE', 'LICENSE.md', 'docs/NOTICE.txt']) assert.equal(scanDiff(diffOf(file, [], [`at ${MAC}`]), {}).length, 0, file)
})

test('an added line whose content starts with ++ is still scanned', () => {
  const diff = ['diff --git a/a.md b/a.md', '--- a/a.md', '+++ b/a.md', '@@ -1,0 +1,2 @@', `+++ ${MAC}`, '+second', ''].join('\n')
  assert.deepEqual(scanDiff(diff, {}).map(f => [f.file, f.line]), [['a.md', 1]])
})

test('annotations escape workflow-command characters in file names', () => {
  const lines = []
  const r = repo({ LICENSE: LICENCE_TEXT, ['a,b:c.md']: `at ${MAC}\n` })
  try {
    run({ mode: 'tree', cwd: r.dir, env: { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }, log: l => lines.push(l) })
    assert.ok(lines.some(l => l.startsWith('::error file=a%2Cb%3Ac.md,')), lines.join('\n'))
  } finally { r.cleanup() }
})

test('role addresses and .local hosts are flagged (the domain may be personal); robots and placeholders are not', () => {
  assert.deepEqual(rules(['hello', 'zelda-family.net'].join('@')), ['email'])
  assert.deepEqual(rules(['zelda', 'zeldas-mac.local'].join('@')), ['email'])
  assert.deepEqual(rules(['noreply', 'anthropic.com'].join('@')), [])
  assert.equal(scan(['zelda', 'zelda-family.net'].join('@'))[0].shown, 'z***@***.net') // the domain is masked down to its TLD
})

test('path shapes: WSL, Git Bash, lowercase and URI-encoded Windows, /var/home, URL-encoded', () => {
  for (const line of [
    ['', 'mnt', 'c', 'Users', 'zelda', 'x'].join('/'), ['', 'c', 'Users', 'zelda', 'x'].join('/'), ['c:', 'users', 'zelda', 'x'].join('\\'),
    ['file://', 'c%3A', 'Users', 'zelda', 'x'].join('/'), ['', 'var', 'home', 'zelda'].join('/'), ['', 'usr', 'home', 'zelda'].join('/'),
    ['%2FUsers', 'zelda', 'x'].join('%2F'), ['zelda', '40zelda-family.net'].join('%'),
  ]) assert.equal(scan(line).length, 1, line)
  assert.deepEqual(rules(['', 'mnt', 'c', 'Users'].join('/')), []) // a bare directory with no user name is not a finding
})

test('file names are scanned for emails and private patterns, and a name that is the finding is never printed', () => {
  const patterns = parsePatterns(CANARY)
  assert.equal(scanDiff(diffOf(`notes/${CANARY}-setup.md`, [], ['fine']), { patterns }).length, 1)
  const r = repo({ LICENSE: LICENCE_TEXT, [`${CANARY}.md`]: 'fine\n' })
  const out = quiet()
  try {
    assert.equal(run({ mode: 'tree', cwd: r.dir, env: { PRIVACY_PATTERNS: CANARY, PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }, log: out.log }), 1)
    assert.ok(!out.lines.join('\n').includes(CANARY))
    assert.match(out.lines.join('\n'), /\[a file name\]/)
  } finally { r.cleanup() }
})

test('text mode scans stdin text (a PR body, a commit log, a report) with the same rules', () => {
  const out = quiet()
  assert.equal(run({ mode: 'text', text: `report\nran in ${MAC}\n`, env: { PRIVACY_PATTERNS_FILE: '/nonexistent' }, log: out.log }), 1)
  assert.ok(!out.lines.join('\n').includes('practice-user'))
  assert.equal(run({ mode: 'text', text: 'nothing here\n', env: { PRIVACY_PATTERNS_FILE: '/nonexistent' }, ...quiet() }), 0)
})

test('allowlist: a private-list or derived entry may not name the value, and the licence check cannot be exempted', () => {
  assert.throws(() => parseAllow(`private-list docs/** ${CANARY}`), /path glob only/)
  assert.doesNotThrow(() => parseAllow('private-list docs/**'))
  assert.throws(() => parseAllow('licence **'), /cannot be exempted/)
})

test('PRIVACY_REQUIRE_PATTERNS makes a missing private list an error instead of a notice', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'a.md': 'ok\n' })
  try {
    const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
    assert.equal(run({ mode: 'tree', cwd: r.dir, env, ...quiet() }), 0)
    assert.equal(run({ mode: 'tree', cwd: r.dir, env: { ...env, PRIVACY_REQUIRE_PATTERNS: 'true' }, ...quiet() }), 2)
    assert.equal(run({ mode: 'tree', cwd: r.dir, env: { ...env, PRIVACY_REQUIRE_PATTERNS: 'true', PRIVACY_PATTERNS: CANARY }, ...quiet() }), 0)
  } finally { r.cleanup() }
})

test('a value added in one commit and removed in the next is still found (every commit is scanned, not the net diff)', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'hello\n' })
  try {
    r.git('checkout', '-q', '-b', 'history')
    writeFileSync(join(r.dir, 'notes.md'), `cd ${MAC}\n`); r.git('add', '-A'); r.git('commit', '-qm', 'add')
    writeFileSync(join(r.dir, 'notes.md'), 'clean\n'); r.git('add', '-A'); r.git('commit', '-qm', 'remove')
    const out = quiet()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'history', env: { PRIVACY_PATTERNS_FILE: '/nonexistent' }, log: out.log }), 1)
    assert.match(out.lines.join('\n'), /notes\.md:1/)
    // a base that is a tree, not a commit (a new root commit pushed to an empty remote), falls back to a plain diff
    const empty = r.git('hash-object', '-t', 'tree', '/dev/null').trim()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: empty, head: 'main', env: { PRIVACY_PATTERNS_FILE: '/nonexistent' }, ...quiet() }), 0)
  } finally { r.cleanup() }
})

test('a Tailscale machine name is flagged', () => {
  assert.deepEqual(rules(['zelda-box', 'tail1234', 'ts', 'net'].join('.')), ['host-name'])
})

test('an allowlist file that names a private value is an error', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, '.github/privacy-allow.txt': `email docs/** ${CANARY}\n`, 'a.md': 'ok\n' })
  try {
    assert.equal(run({ mode: 'tree', cwd: r.dir, env: { PRIVACY_PATTERNS: CANARY, PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }, ...quiet() }), 2)
  } finally { r.cleanup() }
})

test('a root push (an empty-tree base) scans every commit, not just the net change', () => {
  const r = repo({ LICENSE: LICENCE_TEXT })
  try {
    writeFileSync(join(r.dir, 'n.md'), `cd ${MAC}\n`); r.git('add', '-A'); r.git('commit', '-qm', 'add')
    writeFileSync(join(r.dir, 'n.md'), 'clean\n'); r.git('add', '-A'); r.git('commit', '-qm', 'remove')
    const empty = r.git('hash-object', '-t', 'tree', '/dev/null').trim()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: empty, head: 'HEAD', env: { PRIVACY_PATTERNS_FILE: '/nonexistent' }, ...quiet() }), 1)
  } finally { r.cleanup() }
})

test('an allowlist line that exempts everything is rejected', () => {
  assert.throws(() => parseAllow('* **'), /switch the gate off/)
  assert.throws(() => parseAllow('* *'), /switch the gate off/)
})

// Found by review on this repo: the net pass compared the base tip with the head, so a branch behind the base was told it
// had added every line the base had since removed, and advised to rewrite its history.
test('diff mode: a clean branch behind its base is not blamed for what the base removed since', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'old.txt': `cd ${MAC}\n` })
  const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
  const diff = (base, head) => run({ mode: 'diff', cwd: r.dir, base, head, env, ...quiet() })
  try {
    r.git('checkout', '-q', '-b', 'behind', 'main')
    writeFileSync(join(r.dir, 'notes.md'), 'clean\n')
    r.git('add', '-A'); r.git('commit', '-qm', 'clean work')
    r.git('checkout', '-q', 'main')
    writeFileSync(join(r.dir, 'old.txt'), 'tidied\n')
    r.git('add', '-A'); r.git('commit', '-qm', 'the base removes the path')
    assert.equal(diff('main', 'behind'), 0)
    // What the branch itself adds still fails, behind or not.
    r.git('checkout', '-q', 'behind')
    writeFileSync(join(r.dir, 'notes.md'), `mail ${MAIL}\n`)
    r.git('add', '-A'); r.git('commit', '-qm', 'leak')
    assert.equal(diff('main', 'behind'), 1)
  } finally { r.cleanup() }
})

test('only real licence texts are left unscanned; a source file named like one is scanned', () => {
  const added = file => scanDiff([`diff --git a/${file} b/${file}`, `+++ b/${file}`, '@@ -0,0 +1 @@', `+x ${MAIL}`].join('\n'), {}).length
  for (const file of ['LICENSE', 'LICENCE.md', 'web/fonts/NOTICE.txt', 'COPYING']) assert.equal(added(file), 0, file)
  for (const file of ['notice.py', 'src/Notice.tsx', 'license.mjs', 'copying.sh']) assert.equal(added(file), 1, file)
})

test('diff mode: a file turned into a symlink is scanned', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'link': 'a file\n' })
  try {
    r.git('checkout', '-q', '-b', 'linked', 'main')
    rmSync(join(r.dir, 'link'))
    symlinkSync(MAC, join(r.dir, 'link'))
    r.git('add', '-A'); r.git('commit', '-qm', 'now a link')
    const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'linked', env, ...quiet() }), 1)
    assert.equal(run({ mode: 'tree', cwd: r.dir, env, ...quiet() }), 1)   // the target does not exist here
  } finally { r.cleanup() }
})

// Issue #109: `git log -p` shows no patch for a merge, so a value typed into a conflict resolution and removed by a later
// commit was in no patch and not in the net diff. It is still in the branch's history.
test('diff mode: a value typed into a merge\'s conflict resolution and removed later is found', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'one\n' })
  const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
  const commit = (file, text, message) => { writeFileSync(join(r.dir, file), text); r.git('add', '-A'); r.git('commit', '-qm', message) }
  try {
    r.git('checkout', '-q', '-b', 'resolved', 'main')
    commit('README.md', 'branch side\n', 'branch edits the line')
    r.git('checkout', '-q', 'main')
    commit('README.md', 'base side\n', 'base edits the same line')
    r.git('checkout', '-q', 'resolved')
    assert.throws(() => r.git('merge', '-q', 'main'))                     // a real conflict
    commit('README.md', `both sides, ask ${MAIL}\n`, 'merge main, resolved by hand')
    commit('README.md', 'both sides\n', 'tidy the resolution')
    const out = quiet()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'resolved', env, log: out.log }), 1)
    assert.match(out.lines.join('\n'), /README\.md:1 {2}email/)
    assert.ok(!out.lines.join('\n').includes('practice.person'), 'the log must not repeat the email')
    // Merging the base adds nothing of the merge's own when it resolves cleanly or keeps a side, so what the base already
    // published is not blamed on the branch (a first-parent diff of the merge would blame it).
    r.git('checkout', '-q', 'main')
    commit('README.md', `base side, see ${MAC}\n`, 'the base publishes a path')
    commit('other.md', `also ${MAC}\n`, 'and another, in a file the branch never touches')
    r.git('checkout', '-q', '-b', 'kept', 'resolved~2')
    assert.throws(() => r.git('merge', '-q', 'main'))
    commit('README.md', `base side, see ${MAC}\n`, 'merge main, keeping the base side')
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'kept', env, ...quiet() }), 0)
  } finally { r.cleanup() }
})

test('diff mode fails closed, with a reason, on a git too old to show a merge\'s remerge diff', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'one\n' })
  const bin = join(r.dir, '.old-git')
  const path = process.env.PATH
  const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
  const commit = (file, text, message) => { writeFileSync(join(r.dir, file), text); r.git('add', '-A'); r.git('commit', '-qm', message) }
  try {
    r.git('checkout', '-q', '-b', 'plain', 'main')
    commit('notes.md', 'two\n', 'no merge here')
    r.git('checkout', '-q', '-b', 'merged', 'main')
    commit('other.md', 'three\n', 'a side commit')
    r.git('merge', '-q', '--no-ff', '-m', 'merge plain', 'plain')
    const real = execFileSync('sh', ['-c', 'command -v git'], { encoding: 'utf8' }).trim()
    mkdirSync(bin)
    writeFileSync(join(bin, 'git'), `#!/bin/sh\nfor a in "$@"; do [ "$a" = --diff-merges=remerge ] && { echo "fatal: unrecognized argument: $a" >&2; exit 129; }; done\nexec ${real} "$@"\n`, { mode: 0o755 })
    process.env.PATH = `${bin}:${path}`
    // a range with no merge never asks for remerge, so an older git scans it as before
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'plain', env, ...quiet() }), 0)
    // a range with a merge needs it, and fails closed, naming git's own error and the version
    const out = quiet()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'merged', env, log: out.log }), 2)
    assert.match(out.lines.join('\n'), /unrecognized argument/)
    assert.match(out.lines.join('\n'), /git 2\.36 or later/)
  } finally { process.env.PATH = path; r.cleanup() }
})

test('diff mode fails closed, with git\'s error, on a range it cannot resolve', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'one\n' })
  try {
    const out = quiet()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'deadbeef', env: { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }, log: out.log }), 2)
    assert.match(out.lines.join('\n'), /git rev-list failed/)
  } finally { r.cleanup() }
})

test('diff mode fails closed on an octopus merge, whose own lines git does not show', () => {
  const r = repo({ LICENSE: LICENCE_TEXT, 'README.md': 'one\n' })
  const env = { PRIVACY_PATTERNS_FILE: join(r.dir, 'none') }
  const commit = (file, text, message) => { writeFileSync(join(r.dir, file), text); r.git('add', '-A'); r.git('commit', '-qm', message) }
  try {
    for (const b of ['a', 'b']) { r.git('checkout', '-q', '-b', b, 'main'); commit(`${b}.md`, `${b}\n`, b) }
    r.git('checkout', '-q', '-b', 'octo', 'main')
    commit('c.md', 'c\n', 'c')
    r.git('merge', '-q', '--no-commit', 'a', 'b')
    writeFileSync(join(r.dir, 'c.md'), `c, ask ${MAIL}\n`)
    r.git('add', '-A'); r.git('commit', '-qm', 'octopus, with a value typed in')
    commit('c.md', 'c\n', 'remove it')
    const out = quiet()
    assert.equal(run({ mode: 'diff', cwd: r.dir, base: 'main', head: 'octo', env, log: out.log }), 2)
    assert.match(out.lines.join('\n'), /octopus merge/)
    assert.ok(!out.lines.join('\n').includes('practice.person'), 'the log must not repeat the email')
  } finally { r.cleanup() }
})
