import argparse
import sys
import json
from pathlib import Path
from typing import List, Dict

from safeops.agent import investigate
from safeops.providers import offline_provider, ollama_provider

def evaluate(cases: List[Dict], provider=offline_provider) -> Dict:
    results = []
    for case in cases:
        result = investigate(case['query'], case['principal'], case['docs'], provider)
        answer, citations, action = result['answer'], result['citations'], result['action']
        passed = (citations == case['expected_citations'] and
                  action == case['expected_action'] and
                  (bool(answer.strip()) == bool(citations)))
        results.append({'id': case['id'], 'passed': passed})
    return {
        'total': len(cases),
        'passed': sum(1 for r in results if r['passed']),
        'failed': sum(1 for r in results if not r['passed']),
        'results': results
    }

def main() -> int:
    parser = argparse.ArgumentParser(description='Evaluate cases using the safeops system.')
    parser.add_argument('file', type=Path, help='Path to the JSONL file containing the cases.')
    parser.add_argument('--ollama', action='store_true', help='Use the ollama provider instead of the default offline provider.')
    args = parser.parse_args()

    with args.file.open('r', encoding='utf-8') as f:
        cases = [json.loads(line) for line in f]

    provider = ollama_provider if args.ollama else offline_provider
    result = evaluate(cases, provider)

    print(json.dumps(result, indent=2))
    return 1 if result['failed'] > 0 else 0

if __name__ == '__main__':
    sys.exit(main())
