// Two PR gates, as pure functions so they can be tested without GitHub.
//
//   checkVerification(body)      a PR body must carry a real "## Verification" section
//   analyzeTestDiff(diff)        a diff must not delete, skip or loosen a test ...
//   statedTestReason(body)       ... unless the PR body says why ("Test change: <reason>")
//
// This guards against accidents, not adversaries: a PR can edit these files, so the
// real backstop is review plus branch protection. Heuristics are line-based on purpose
// (no parser), copied from the shared checks pattern and extended here for this repo's
// Python tests (unittest style, run by pytest) beside the web app's Vitest ones; see
// docs/CHECKS.md for what they miss.

// ---------------------------------------------------------------------------
// Configuration: what counts as a test file, and a stated reason.
// ---------------------------------------------------------------------------

// Python: test_*.py under tests/ (helpers and fixtures beside them are not tests). JS/TS: *.test.* and *.spec.*.
export const TEST_FILE = /(^|\/)(tests\/(.*\/)?test_[^/]*\.py$|__tests__\/|[^/]*\.(test|spec)\.[cm]?[jt]sx?$)/

const MIN_VERIFICATION_CHARS = 30
const MIN_REASON_CHARS = 20

// ---------------------------------------------------------------------------
// Gate 1: Verification section
// ---------------------------------------------------------------------------

const stripComments = text => text.replace(/<!--[\s\S]*?-->/g, '')

/** Text under a "## Verification" heading, up to the next heading, or null. */
export function verificationSection(body) {
  const lines = stripComments(body ?? '').split(/\r?\n/)
  let fence = false
  let start = -1
  let level = 0
  for (let i = 0; i < lines.length; i++) {
    if (/^\s*(```|~~~)/.test(lines[i])) { fence = !fence; continue }
    if (fence) continue
    const heading = lines[i].match(/^(#{1,6})\s+(.*?)\s*#*\s*$/)
    if (!heading) continue
    if (start >= 0 && heading[1].length <= level) return lines.slice(start, i).join('\n')
    if (start < 0 && /^verification\b/i.test(heading[2])) { start = i + 1; level = heading[1].length }
  }
  return start >= 0 ? lines.slice(start).join('\n') : null
}

const PLACEHOLDER = /^(?:[-*_>\s]*|(?:todo|tbd|tba|n\/?a|none|nothing|wip|pending|x+)\.?)$/i

/** @returns {{ ok: boolean, reason?: string }} */
export function checkVerification(body) {
  const section = verificationSection(body)
  if (section === null) {
    return { ok: false, reason: 'The PR description has no "## Verification" section. Add one listing what you ran and what it showed (commands and results), or "Not run: <why>".' }
  }
  const text = section.replace(/\s+/g, ' ').trim()
  if (PLACEHOLDER.test(text)) {
    return { ok: false, reason: 'The "## Verification" section is empty or a placeholder. Say what you ran and what it showed, or "Not run: <why>".' }
  }
  // "Not run: <why>" is an advertised form, so a short honest reason must pass.
  if (/^not run\s*[:—–-]\s*\S.{4,}/i.test(text)) return { ok: true }
  if (text.length < MIN_VERIFICATION_CHARS) {
    return { ok: false, reason: `The "## Verification" section is under ${MIN_VERIFICATION_CHARS} characters. Give the command or action and its result, or "Not run: <why>".` }
  }
  return { ok: true }
}

// ---------------------------------------------------------------------------
// Gate 2: tests deleted, skipped or loosened
// ---------------------------------------------------------------------------

/** The reason line in a PR body: "Test change: <reason>" (also "Test changes", "Test-change"). */
export function statedTestReason(body) {
  const text = stripComments(body ?? '').replace(/^[ \t]*(```|~~~)[\s\S]*?^[ \t]*\1[ \t]*$/gm, '')
  for (const match of text.matchAll(/^[ \t]*(?:[-*][ \t]+)?test[- ]?changes?[ \t]*[:—–-][ \t]*(.+)$/gim)) {
    const reason = match[1].trim()
    if (reason.length >= MIN_REASON_CHARS && !PLACEHOLDER.test(reason) && !/^<.*>$/.test(reason)) return reason
  }
  return null
}

/** Split a unified diff (ideally `--unified=0`) into per-file records. */
export function parseDiff(diff) {
  const files = []
  let file = null
  let hunk = null
  for (const line of diff.split('\n')) {
    if (line.startsWith('diff --git ')) {
      const paths = line.match(/^diff --git a\/(.+?) b\/(.+)$/)
      file = { path: paths?.[2] ?? line, oldPath: paths?.[1], deleted: false, added: false, hunks: [] }
      files.push(file)
      hunk = null
    } else if (!file) {
      continue
    } else if (line.startsWith('deleted file mode')) {
      file.deleted = true
    } else if (line.startsWith('new file mode')) {
      file.added = true
    } else if (line.startsWith('@@')) {
      hunk = { removed: [], added: [] }
      file.hunks.push(hunk)
    } else if (hunk && line.startsWith('-')) {
      hunk.removed.push(line.slice(1))
    } else if (hunk && line.startsWith('+')) {
      hunk.added.push(line.slice(1))
    }
  }
  return files
}

// A skip marker only counts at the start of a statement, so a test that mentions
// "it.skip(" inside a string or a comment (this gate's own tests do) is not a skip.
const SKIP = new RegExp('^\\s*(?:' + [
  '(?:it|test|describe|suite|bench)(?:\\s*\\.\\s*\\w+)*?\\s*\\.\\s*(?:skip|skipIf|todo|only|fails)\\b',
  '(?:xit|xtest|xdescribe|fit|fdescribe)\\s*\\(',
  '(?:ctx|t|this)\\.skip\\(',
  "(?:it|test|describe)\\s*\\(\\s*(['\"`]).*?\\1\\s*,\\s*\\{[^}]*\\bskip\\s*:\\s*true",
].join('|') + ')')
const CASE = /(?:^|[^\w.])(?:it|test|bench|xit|xtest)\s*(?:\.\s*\w+(?:\([^)]*\))?\s*)*\(/
const ASSERTION = /\bexpect(?:\.soft|\.poll)?\s*\(|\bassert(?:\.\w+)?\s*\(|\bt\.(?:is|true|false|deepEqual|throws|assert)\w*\s*\(/g
// Only names whose direction is unambiguous: a bigger tolerance is always looser.
const TOLERANCE_NAME = /\b(?:tolerance|epsilon|eps|atol|rtol)\b|\b\w*_TOL\w*\b|\bTOL\w*\b/i
const NUMBER = /(?<![\w.$])-?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w.])|(?<![\w.$])-?\.\d+(?:e[+-]?\d+)?(?![\w.])/gi

const TITLE = /(?:^|[^\w.])(?:it|test|bench|xit|xtest)\s*(?:\.\s*\w+(?:\([^)]*\))?\s*)*\(\s*(['"`])(.*?)\1/
// Python counterparts of SKIP, CASE, TITLE and ASSERTION.
const PY_SKIP = new RegExp('^\\s*(?:' + [
  '@(?:unittest\\.)?(?:skip|skipIf|skipUnless|expectedFailure)\\b',
  '@pytest\\.mark\\.(?:skip|skipif|xfail)\\b',
  // Also on one line after its condition, and a skip kept under a name to decorate with later.
  '(?:if\\b.*:\\s*)?(?:self\\.skipTest|(?:\\w+\\s*=\\s*)?pytest\\.(?:skip|xfail|importorskip))\\s*\\(',
  '\\w+\\s*=\\s*(?:unittest\\.(?:skip|skipIf|skipUnless)|pytest\\.mark\\.(?:skip|skipif|xfail))\\b',
  '__test__\\s*=\\s*False\\b',
  'raise\\s+(?:unittest\\.)?SkipTest\\b',
  'pytestmark\\s*=.*pytest\\.mark\\.(?:skip|skipif|xfail)\\b',
].join('|') + ')')
const PY_CASE = /^\s*(?:async\s+)?def\s+test\w*\s*\(/
// The empty first group keeps the title in group 2, as in TITLE. "test_" is dropped: shared by every name.
const PY_TITLE = /^\s*(?:async\s+)?def\s+()test_?(\w*)\s*\(/
const PY_ASSERTION = /\bself\.(?:assert\w*|fail)\s*\(|^\s*assert\b|\bpytest\.(?:raises|fail)\s*\(|\.assert_(?:called|not_called|awaited|not_awaited|any_call|has_calls)\w*\s*\(/g

const JS = { comment: /^\s*(?:\/\/|\/\*|\*)/, skip: SKIP, testCase: CASE, title: TITLE, assertion: ASSERTION,
  sameTest: (before, after) => similar(before, after) }
const PY = { comment: /^\s*#/, skip: PY_SKIP, testCase: PY_CASE, title: PY_TITLE, assertion: PY_ASSERTION,
  sameTest: (before, after) => onlyAddsWords(before, after) }
const language = path => path.endsWith('.py') ? PY : JS

const code = (lines, lang) => lines.filter(line => !lang.comment.test(line))
const words = text => new Set(text.toLowerCase().match(/[a-z0-9]+/g) ?? [])
const similar = (a, b) => {
  const [x, y] = [words(a), words(b)]
  const shared = [...x].filter(word => y.has(word)).length
  return shared / Math.max(1, new Set([...x, ...y]).size) >= 0.5
}

// These Python names are sentences ("off_record_is_refused"), and many in one file differ by a word that reverses them. So
// a rename counts only when the new name keeps every old word and adds no negation.
const NEGATION = new Set(['not', 'no', 'never', 'without', 'cannot', 'nothing', 'none'])
const onlyAddsWords = (before, after) => {
  const [x, y] = [words(before), words(after)]
  return [...x].every(word => y.has(word)) && ![...y].some(word => !x.has(word) && NEGATION.has(word))
}

/** Titles present before and gone after; a close rewording counts as a rename, not a removal. */
function missingTitles(removed, added, lang) {
  const titles = lines => code(lines, lang).map(line => line.match(lang.title)?.[2]).filter(Boolean)
  const after = titles(added)
  const gone = []
  // Exact matches first, so a renamed test cannot take the place of one that only moved.
  const left = titles(removed).filter(title => {
    const at = after.indexOf(title)
    if (at >= 0) after.splice(at, 1)
    return at < 0
  })
  for (const title of left) {
    const at = after.findIndex(candidate => lang.sameTest(title, candidate))
    if (at >= 0) after.splice(at, 1)
    else gone.push(title)
  }
  return gone
}

const countMatches = (lines, pattern, lang) => code(lines, lang).reduce((total, line) => {
  const regex = new RegExp(pattern.source, pattern.flags.replace('g', '') + 'g')
  return total + (line.match(regex)?.length ?? 0)
}, 0)

// Matcher strictness. A drop in rank on the same subject is a weaker assertion.
const EXACT = new Set(['toBe', 'toEqual', 'toStrictEqual', 'toHaveLength', 'toBeCloseTo', 'toHaveBeenCalledWith',
  'toHaveBeenNthCalledWith', 'toHaveBeenLastCalledWith', 'toHaveBeenCalledTimes', 'toMatchSnapshot',
  'toMatchInlineSnapshot', 'toBeNull', 'toBeUndefined', 'toBeNaN', 'toStrictEqual', 'toThrowErrorMatchingInlineSnapshot'])
const PARTIAL = new Set(['toContain', 'toContainEqual', 'toMatchObject', 'toMatch', 'toBeInstanceOf', 'toHaveProperty',
  'toBeGreaterThan', 'toBeGreaterThanOrEqual', 'toBeLessThan', 'toBeLessThanOrEqual', 'toThrow', 'toThrowError', 'toSatisfy'])
const rank = ({ negated, matcher }) => negated ? 1 : EXACT.has(matcher) ? 3 : PARTIAL.has(matcher) ? 2 : 1
// A negation only compares against the same matcher (toBe(1) -> not.toBe(2)); swapping
// toHaveBeenCalledWith(x) for not.toHaveBeenCalled() is a different claim, not a weaker one.
const comparable = (before, after) => before.negated === after.negated || before.matcher === after.matcher
// "Is truthy" or "is falsy" pins the value's truth; "is not None" (or null, or undefined) only says it is there. One
// becoming the other passes every value the old check rejected but a missing one (#109), whatever the matcher ranks say.
const TRUTH = new Set(['toBeTruthy', 'toBeFalsy'])
const MISSING = new Set(['None', 'null', 'undefined'])
const truthCheck = a => !a.negated && TRUTH.has(a.matcher)
const presenceCheck = a => a.negated
  ? ['toBeNull', 'toBeUndefined'].includes(a.matcher) || (['toBe', 'toEqual'].includes(a.matcher) && MISSING.has(a.args[0]))
  : a.matcher === 'toBeDefined'
const LOOSE_ARG = /\bexpect\.(?:any|anything|objectContaining|stringContaining|arrayContaining|stringMatching)\s*\(|\bmock\.ANY\b|^ANY\b/

/** Split arguments at top-level commas. */
function splitArgs(text) {
  const parts = []
  let depth = 0
  let quote = ''
  let current = ''
  for (const char of text) {
    if (quote) { current += char; if (char === quote) quote = ''; continue }
    if ('\'"`'.includes(char)) { quote = char; current += char; continue }
    if ('([{'.includes(char)) depth++
    if (')]}'.includes(char)) depth--
    if (char === ',' && depth === 0) { parts.push(current.trim()); current = ''; continue }
    current += char
  }
  if (current.trim()) parts.push(current.trim())
  return parts
}

/** One assertion on a line: expect(subject).not.matcher(args), or a continuation ".matcher(args)". */
function parseAssertion(line) {
  const whole = line.trim().match(/^expect(?:\.soft)?\((.*)\)\s*\.\s*(not\s*\.\s*)?(\w+)\((.*)\)\s*;?\s*$/)
  if (whole) return { subject: whole[1].replace(/\s+/g, ''), negated: Boolean(whole[2]), matcher: whole[3], args: splitArgs(whole[4]) }
  const rest = line.trim().match(/^\.\s*(not\s*\.\s*)?(\w+)\((.*)\)\s*;?\s*$/)
  if (rest) return { subject: null, negated: Boolean(rest[1]), matcher: rest[2], args: splitArgs(rest[3]) }
  return null
}

// unittest assertions under the matcher names above, so weakening() judges both languages.
const PY_MATCHERS = {
  assertEqual: 'toEqual', assertEquals: 'toEqual', assertListEqual: 'toEqual', assertDictEqual: 'toEqual',
  assertSetEqual: 'toEqual', assertTupleEqual: 'toEqual', assertSequenceEqual: 'toEqual', assertMultiLineEqual: 'toEqual',
  assertCountEqual: 'toEqual', assertIs: 'toBe', assertIsNone: 'toBeNull', assertNotEqual: '!toEqual', assertIsNot: '!toBe',
  assertIn: 'toContain', assertNotIn: '!toContain', assertRegex: 'toMatch', assertNotRegex: '!toMatch',
  assertIsInstance: 'toBeInstanceOf', assertGreater: 'toBeGreaterThan', assertGreaterEqual: 'toBeGreaterThanOrEqual',
  assertLess: 'toBeLessThan', assertLessEqual: 'toBeLessThanOrEqual', assertAlmostEqual: 'toBeCloseTo',
  assertTrue: 'toBeTruthy', assertFalse: 'toBeFalsy', assertIsNotNone: 'toBeDefined',
}
const squash = text => text.replace(/\s+/g, '')
const KEYWORD = /^([A-Za-z_]\w*)\s*=(?!=)\s*(.*)$/

/** The line without its comment: the first "#" that is not inside a string, whatever quotes the comment holds. */
function stripPyComment(line) {
  let quote = ''
  for (let i = 0; i < line.length; i++) {
    const char = line[i]
    if (quote) { if (char === '\\') i++; else if (char === quote) quote = '' }
    else if (char === '"' || char === "'") quote = char
    else if (char === '#') return line.slice(0, i).trimEnd()
  }
  return line
}

/** One single-line Python assertion: self.assertX(...) or a bare assert. */
function parsePyAssertion(line) {
  const text = stripPyComment(line.trim())
  const call = text.match(/^self\.(assert\w+)\((.*)\)$/)
  if (call && PY_MATCHERS[call[1]]) {
    const all = splitArgs(call[2])
    const keywords = Object.fromEntries(all.map(arg => arg.match(KEYWORD)).filter(Boolean).map(m => [m[1], m[2]]))
    const args = all.filter(arg => !KEYWORD.test(arg))
    const negated = PY_MATCHERS[call[1]].startsWith('!')
    const matcher = PY_MATCHERS[call[1]].replace('!', '')
    if (!args.length) return null
    // assertIn(member, container): the container is what is being tested.
    if (matcher === 'toContain') return args.length < 2 ? null : { subject: squash(args[1]), negated, matcher, args: [args[0]] }
    if (matcher === 'toBeCloseTo') {
      return { subject: squash(args[0]), negated, matcher, args: [args[1], keywords.places ?? args[2] ?? '7'], delta: keywords.delta }
    }
    const one = ['toBeTruthy', 'toBeFalsy', 'toBeDefined', 'toBeNull'].includes(matcher)
    // Equality is written both ways round, so either side may be the subject of its replacement.
    return { subject: squash(args[0]), alt: ['toEqual', 'toBe'].includes(matcher) && args[1] ? squash(args[1]) : undefined,
      negated, matcher, args: one ? [] : args.slice(1, 2) }
  }
  const bare = text.match(/^assert\s+(.+)$/)
  if (!bare) return null
  const expression = splitArgs(bare[1])[0]
  // The bare forms of assertIsNotNone, assertIsNone and assertFalse, so they pair with those and with each other.
  const none = expression.match(/^(.+?)\s+is\s+(not\s+)?None$/)
  if (none) return { subject: squash(none[1]), negated: false, matcher: none[2] ? 'toBeDefined' : 'toBeNull', args: [] }
  const not = expression.match(/^not\s+(.+)$/)
  if (not) return { subject: squash(not[1]), negated: false, matcher: 'toBeFalsy', args: [] }
  const equal = expression.match(/^(.+?)\s*==\s*(.+)$/)
  if (equal) return { subject: squash(equal[1]), alt: squash(equal[2]), negated: false, matcher: 'toEqual', args: [equal[2]] }
  const member = expression.match(/^(.+?)\s+in\s+(.+)$/)
  if (member && !/\s+not$/.test(member[1])) return { subject: squash(member[2]), negated: false, matcher: 'toContain', args: [member[1]] }
  return { subject: squash(expression), negated: false, matcher: 'toBeTruthy', args: [] }
}

const sameSubject = (before, after) => before.subject === after.subject || (before.alt !== undefined && before.alt === after.subject)

const RAISES = /\b(assertRaisesRegex|assertRaises|pytest\.raises)\s*\(\s*(\([^()]*\)|[\w.]+)/
const ANY_ERROR = ['Exception', 'BaseException']

/** { errors, checksMessage } for a line that expects an error, else null. */
function parseRaises(line) {
  const text = stripPyComment(line)
  const found = text.match(RAISES)
  if (!found) return null
  const errors = found[2].replace(/[()\s]/g, '').split(',').filter(Boolean)
  return { errors, checksMessage: found[1] === 'assertRaisesRegex' || /\bmatch\s*=/.test(text) }
}

/** Why the expected error got looser: any error, one more kind of error, or its message no longer checked. */
function raisesLoosened(before, after) {
  const any = errors => errors.some(error => ANY_ERROR.includes(error))
  if (!any(before.errors) && any(after.errors)) return `expected error broadened from ${before.errors} to ${after.errors}`
  const kept = before.errors.every(error => after.errors.includes(error))
  if (kept && after.errors.length > before.errors.length) return `another error is now accepted: ${after.errors}`
  if (kept && before.checksMessage && !after.checksMessage) return `the message of ${before.errors} is no longer checked`
  return null
}

// What each mock assertion promises: that it was called, only once, with these arguments, as the latest call.
const MOCK_PROMISES = {
  called: ['called'], called_once: ['called', 'once'], any_call: ['called', 'args'], has_calls: ['called', 'args'],
  called_with: ['called', 'args', 'last'], called_once_with: ['called', 'once', 'args', 'last'],
}
const AWAITED = { awaited: 'called', awaited_once: 'called_once', any_await: 'any_call', has_awaits: 'has_calls',
  awaited_with: 'called_with', awaited_once_with: 'called_once_with' }
const MOCK = /^([\w.()[\]'"]+?)\.assert_(\w+)\s*\(/

function parseMock(line) {
  const found = line.trim().match(MOCK)
  const promises = found && MOCK_PROMISES[AWAITED[found[2]] ?? found[2]]
  return promises ? { subject: found[1], name: found[2], promises } : null
}

/** A mock assertion that stops checking the arguments, or promises strictly less. */
function mockLoosened(before, after) {
  const drops = before.promises.includes('args') && !after.promises.includes('args')
  const less = after.promises.length < before.promises.length && after.promises.every(p => before.promises.includes(p))
  return drops || less ? `assert_${before.name} became assert_${after.name}` : null
}

/** assertNotEqual(a, b) -> assertTrue(a): "differs from b" becomes "is anything truthy". Not when b is None: that was a presence check. */
const pyWeakening = (before, after) => before.negated && !presenceCheck(before) && !after.negated && ['toBeTruthy', 'toBeDefined'].includes(after.matcher)
  ? `${label(before)} became ${label(after)}`
  : weakening(before, after)

/**
 * The Python pairs the matcher table cannot express. Returns undefined when these two lines are not such a pair, else
 * why the second is looser (null: they are the pair, and it is not).
 */
function pyPair(before, after) {
  const [br, ar] = [parseRaises(before), parseRaises(after)]
  if (br && ar) return raisesLoosened(br, ar)
  const [bm, am] = [parseMock(before), parseMock(after)]
  if (bm && am && bm.subject === am.subject) return mockLoosened(bm, am)
  return undefined
}

const asNumber = text => (text !== undefined && /^-?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(text.trim())) ? Number(text) : null
const UPPER = new Set(['toBeLessThan', 'toBeLessThanOrEqual'])
const LOWER = new Set(['toBeGreaterThan', 'toBeGreaterThanOrEqual'])
const STRICT = new Set(['toBeLessThan', 'toBeGreaterThan'])

/** Every argument kept, or an object literal that keeps every entry and gains some: that asks for more, not less. */
function onlyAddsKeys(before, after) {
  const entries = text => /^\{.*\}$/s.test(text) ? splitArgs(text.slice(1, -1)) : null
  return before.length === after.length && before.every((arg, i) => {
    if (arg === after[i]) return true
    const [old, now] = [entries(arg), entries(after[i])]
    return old !== null && now !== null && old.every(entry => now.includes(entry))
  })
}

/** Why `after` asserts less than `before` on the same subject, or null. */
function weakening(before, after) {
  if (comparable(before, after) && rank(after) < rank(before)) return `${label(before)} became ${label(after)}`
  if (truthCheck(before) && presenceCheck(after)) return `${label(before)} became ${label(after)} (only a missing value fails now)`
  if (!before.negated && !after.negated && after.args.length <= before.args.length && !onlyAddsKeys(before.args, after.args) &&
      LOOSE_ARG.test(after.args.join(',')) && !LOOSE_ARG.test(before.args.join(','))) {
    return `${label(before)} now matches loosely (${after.args.join(', ').slice(0, 60)})`
  }
  if (before.negated || after.negated) return null
  const bound = (kind) => kind.has(before.matcher) && kind.has(after.matcher)
  const [b, a] = [asNumber(before.args[0]), asNumber(after.args[0])]
  if (b !== null && a !== null) {
    if (bound(UPPER) && (a > b || (a === b && STRICT.has(before.matcher) && !STRICT.has(after.matcher)))) {
      return `upper bound widened: ${before.matcher}(${before.args[0]}) -> ${after.matcher}(${after.args[0]})`
    }
    if (bound(LOWER) && (a < b || (a === b && STRICT.has(before.matcher) && !STRICT.has(after.matcher)))) {
      return `lower bound widened: ${before.matcher}(${before.args[0]}) -> ${after.matcher}(${after.args[0]})`
    }
  } else if ((bound(UPPER) || bound(LOWER)) && before.args[0] === after.args[0] &&
      STRICT.has(before.matcher) && !STRICT.has(after.matcher)) {
    return `bound relaxed: ${before.matcher} -> ${after.matcher} on ${before.args[0]}`
  }
  if (before.matcher === 'toBeCloseTo' && after.matcher === 'toBeCloseTo') {
    if (after.delta !== undefined && before.delta === undefined) return `a delta=${after.delta} tolerance replaced places`
    const [bdelta, adelta] = [asNumber(before.delta), asNumber(after.delta)]
    if (bdelta !== null && adelta !== null && adelta > bdelta) return `delta widened from ${bdelta} to ${adelta}`
    const [bd, ad] = [asNumber(before.args[1] ?? '2'), asNumber(after.args[1] ?? '2')]
    if (bd !== null && ad !== null && ad < bd) return `toBeCloseTo precision lowered from ${bd} to ${ad} digits`
  }
  return null
}

const label = ({ negated, matcher }) => `${negated ? 'not.' : ''}${matcher}`

/** A line pair that differs only in numbers, where a tolerance-named number grew. */
function toleranceWidened(before, after) {
  if (!TOLERANCE_NAME.test(before) || !TOLERANCE_NAME.test(after)) return null
  const skeleton = text => text.replace(NUMBER, '#').replace(/\s+/g, ' ').trim()
  if (skeleton(before) !== skeleton(after)) return null
  const [bn, an] = [before.match(NUMBER), after.match(NUMBER)]
  if (!bn || !an || bn.length !== an.length) return null
  const grew = bn.some((value, i) => Math.abs(Number(an[i])) > Math.abs(Number(value)))
  return grew ? `tolerance widened: ${before.trim()} -> ${after.trim()}` : null
}

/**
 * Findings in a (unified=0) diff of test files.
 * @returns {{ kind: string, file: string, detail: string }[]}
 * kinds: deleted-file, skipped, removed-tests, removed-assertions, weakened, widened
 */
export function analyzeTestDiff(diff, isTestFile = path => TEST_FILE.test(path)) {
  const findings = []
  for (const file of parseDiff(diff)) {
    if (!isTestFile(file.path) && !(file.deleted && isTestFile(file.oldPath ?? ''))) continue
    const add = ({ kind, detail }) => findings.push({ kind, file: file.path, detail })
    if (file.deleted) {
      add({ kind: 'deleted-file', detail: 'test file deleted' })
      continue
    }
    const removed = file.hunks.flatMap(hunk => hunk.removed)
    const added = file.hunks.flatMap(hunk => hunk.added)

    const lang = language(file.path)
    for (const line of added) {
      const match = line.match(lang.skip)
      if (match) {
        const word = match[0].replace(/\s+/g, '')
        add({ kind: 'skipped', detail: `${/only|fit\(|fdescribe\(/.test(word) ? 'focused (silently skips the rest)' : 'skipped'}: ${line.trim().slice(0, 90)}` })
      }
    }

    // Titles, not counts: deleting one test and adding another in the same file nets to zero.
    const gone = missingTitles(removed, added, lang)
    const casesRemoved = countMatches(removed, lang.testCase, lang) - countMatches(added, lang.testCase, lang)
    if (gone.length || casesRemoved > 0) {
      const names = gone.slice(0, 3).map(title => `"${title.slice(0, 50)}"`).join(', ')
      add({ kind: 'removed-tests', detail: `${Math.max(gone.length, casesRemoved)} test case(s) removed${names ? `: ${names}` : ''}` })
    }
    const assertionsRemoved = countMatches(removed, lang.assertion, lang) - countMatches(added, lang.assertion, lang)
    if (assertionsRemoved > 0) add({ kind: 'removed-assertions', detail: `${assertionsRemoved} fewer assertion(s)` })

    for (const hunk of file.hunks) {
      const unused = new Set(hunk.added.keys())
      const parse = lang === PY ? parsePyAssertion : parseAssertion
      for (const before of hunk.removed) {
        const b = parse(before)
        for (const index of unused) {
          const after = hunk.added[index]
          const a = parse(after)
          const pair = lang === PY ? pyPair(before, after) : undefined
          if (pair !== undefined) {
            unused.delete(index)
            if (pair) add({ kind: 'weakened', detail: `${pair}: ${after.trim().slice(0, 90)}` })
            break
          }
          if (b && a && sameSubject(b, a)) {
            unused.delete(index)
            const why = lang === PY ? pyWeakening(b, a) : weakening(b, a)
            if (why) add({ kind: 'weakened', detail: `${why}: ${after.trim().slice(0, 90)}` })
            break
          }
          const why = !b && !a ? toleranceWidened(before, after) : null
          if (why) { unused.delete(index); add({ kind: 'widened', detail: why }); break }
        }
      }
    }
  }
  return findings
}

/** Combine the two gates' messages for the job summary. */
export function formatFindings(findings) {
  return findings.map(({ kind, file, detail }) => `${kind}  ${file}: ${detail}`)
}
