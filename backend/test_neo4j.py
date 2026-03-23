"""Quick Neo4j connection tester — bypasses .env parsing."""
from neo4j import GraphDatabase
import sys

uri = input("Paste your Neo4j URI: ").strip()
user = input("Username (press Enter for 'neo4j'): ").strip() or "neo4j"
password = input("Paste your password: ").strip()

print(f"\nTesting connection...")
print(f"  URI:  {uri}")
print(f"  User: {user}")
print(f"  Pass: {password[:3]}...{password[-3:]} (length={len(password)})")

try:
    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    print("\n✅ SUCCESS — Connected to Neo4j!")
    
    with driver.session() as session:
        result = session.run("RETURN 1 AS test")
        print(f"✅ Query test passed: {result.single()['test']}")
    
    driver.close()
    print("\nYour credentials work! Make sure your .env matches exactly.")
except Exception as e:
    print(f"\n❌ FAILED: {e}")
    print("\nPossible fixes:")
    print("  1. Double-check the password was copied correctly")
    print("  2. Wait 2-3 minutes if the instance was just created")
    print("  3. Make sure the URI starts with 'neo4j+s://'")
