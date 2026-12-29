"""Independent text reviews with the review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batch b001 b002 ..     docs/reviewer-brief.md on work/review/<batch>.txt
    python -X utf8 tools/review.py story [CHAPTER ..]     docs/story-reviewer-brief.md on work/qa/story/chapters/;
                                                          without names: every chapter with no current verdict

Reports: work/review/<batch>.md, work/qa/story/reports/<chapter>.md; story verdicts go to work/qa/story/verdicts/.
Reports that exist and are newer than their input are kept (--again redoes them).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT/'work/qa/story'
AGENT = 'codex'
DOCS = ('docs/style-reference.md', 'docs/phrases.tsv', 'glossary.md')


def tool(name, *args, stdin=None):
    return subprocess.run([sys.executable, '-X', 'utf8', *([str(ROOT/'tools/skill.py'), name] if name != 'batches.py'
                                                          else [str(ROOT/'tools/batches.py')]), *map(str, args)],
                          cwd=ROOT, input=stdin, capture_output=True, text=True, encoding='utf8', errors='replace')


def review(brief, source, out):
    parts = [(ROOT/brief).read_text(encoding='utf8'),
             'Everything you need is below, except docs/synopsis.md, which you can read in the current folder. '
             'You review only; do not run the build or any tests.']
    for doc in DOCS:
        parts.append(f'\n===== {doc} =====\n' + (ROOT/doc).read_text(encoding='utf8'))
    parts.append(f'\n===== {source.name}: review this =====\n' + source.read_text(encoding='utf8'))
    out.parent.mkdir(parents=True, exist_ok=True)
    done = tool('review_agent.py', AGENT, '--out', out, stdin='\n'.join(parts))
    text = out.read_text(encoding='utf8') if out.exists() else ''
    if done.returncode or '### Assessment' not in text:
        return f'{source.stem}: FAILED {done.stdout[-300:]}{done.stderr[-300:]}'
    return f"{source.stem}: {text.split('### Assessment')[1].strip().splitlines()[0][:150]}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kind', choices=('batch', 'story'))
    parser.add_argument('names', nargs='*')
    parser.add_argument('--again', action='store_true')
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    jobs = []
    if args.kind == 'batch':
        for name in args.names:
            source = ROOT/f'work/review/{name}.txt'
            source.parent.mkdir(parents=True, exist_ok=True)
            made = tool('batches.py', 'pairs', name, '--out', source)
            if made.returncode:
                sys.exit(made.stdout + made.stderr)
            jobs.append(('docs/reviewer-brief.md', source, source.with_suffix('.md')))
    else:
        for source in sorted((STORY/'chapters').glob('*.txt')):
            out = STORY/'reports'/f'{source.stem}.md'
            if source.stem in args.names or not args.names and not (
                    out.exists() and out.stat().st_mtime > source.stat().st_mtime):
                jobs.append(('docs/story-reviewer-brief.md', source, out))
    jobs = [j for j in jobs if args.again or args.kind == 'story' or not j[2].exists()]
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for (_, source, out), line in zip(jobs, pool.map(lambda j: review(*j), jobs)):
            print(line, flush=True)
            failed += 'FAILED' in line
            if args.kind == 'story' and 'FAILED' not in line:
                verdict = STORY/'verdicts'/f'{source.stem}.tsv'
                verdict.parent.mkdir(parents=True, exist_ok=True)
                made = tool('qa_gate.py', 'verdict', out, verdict, '--polish', ROOT/'docs/polish.md')
                if made.returncode:
                    print(made.stdout, made.stderr)
                    failed += 1
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
