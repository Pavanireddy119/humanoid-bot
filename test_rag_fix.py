"""Quick test to verify RAG fixes are working correctly."""
import sys
sys.path.insert(0, '.')

from backend.rag import rag_engine, _tokens, _score_bm25_like

print("=" * 70)
print("TEST: RAG Engine Improvements Verification")
print("=" * 70)

# Test 1: Credit card query - should return cards.txt FIRST
print("\n\n--- Test 1: Credit Card Query 'credit card cashback benefits' ---")
results = rag_engine.search("credit card cashback benefits", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 2: Loan query - should return loan_policy.txt FIRST
print("\n--- Test 2: Loan Query 'home loan interest rate eligibility' ---")
results = rag_engine.search("home loan interest rate eligibility", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 3: Investment query - should return investments.txt FIRST
print("\n--- Test 3: Investment Query 'fixed deposit FD interest rates' ---")
results = rag_engine.search("fixed deposit FD interest rates", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 4: FAQ query - should return faq.txt FIRST
print("\n--- Test 4: FAQ Query 'how to open savings account online' ---")
results = rag_engine.search("how to open savings account online", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 5: Security query - should return faq.txt FIRST
print("\n--- Test 5: Security Query 'my card is stolen what should i do' ---")
results = rag_engine.search("my card is stolen what should i do", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")
    print(f"  TEXT: {r['text'][:200]}...")
    print()

# Test 6: Fraud query
print("\n--- Test 6: Fraud Query 'fraud transaction not made by me' ---")
results = rag_engine.search("fraud transaction not made by me", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 7: Personal loan query
print("\n--- Test 7: Personal Loan Query ---")
results = rag_engine.search("personal loan documents and eligibility", top_k=4)
print(f"Results found: {len(results)}")
for r in results:
    print(f"  SOURCE: {r['source']}")

# Test 8: Verify avg_doc_len and idf_map are populated
print("\n--- Test 8: Index Statistics ---")
print(f"Total documents indexed: {len(rag_engine.documents)}")
print(f"Average document length: {rag_engine._avg_doc_len:.2f} tokens")
print(f"IDF map entries: {len(rag_engine._idf_map)}")
print(f"Sample IDF values:")
sample_terms = ['loan', 'card', 'credit', 'interest', 'rate', 'savings', 'account']
for term in sample_terms:
    if term in rag_engine._idf_map:
        print(f"  '{term}': {rag_engine._idf_map[term]:.4f}")

# Test 9: BM25 scoring produces non-zero scores for relevant docs
print("\n--- Test 9: BM25 Scoring ---")
query = "credit card cashback"
expanded = rag_engine._expand_query(query)
print(f"Original: '{query}'")
print(f"Expanded: '{expanded}'")

# Check scores from cards.txt specifically
for item in rag_engine.documents:
    if item["source"] == "cards.txt":
        score = _score_bm25_like(expanded, item["text"], rag_engine._avg_doc_len, rag_engine._idf_map)
        print(f"  Doc '{item['source']}': score = {score:.4f}")

print("\n" + "=" * 70)
print("ALL TESTS COMPLETE")
print("=" * 70)