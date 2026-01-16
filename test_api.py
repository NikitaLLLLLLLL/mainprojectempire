import asyncio
import os
from dotenv import load_dotenv
from aiocryptopay import AioCryptoPay

load_dotenv()

async def test_api():
    token = os.getenv("CRYPTO_PAY_TOKEN")
    print(f"Token: {token}")
    
    # Тест testnet
    print("\n1. Testing testnet...")
    try:
        crypto = AioCryptoPay(token=token, network='testnet')
        result = await crypto.get_me()
        print(f"✅ Success! App: {result.app_name}")
        await crypto.close()
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}")
        print(f"   Message: {e}")
    
    # Тест mainnet
    print("\n2. Testing mainnet...")
    try:
        crypto = AioCryptoPay(token=token, network='mainnet')
        result = await crypto.get_me()
        print(f"✅ Success! App: {result.app_name}")
        await crypto.close()
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}")
        print(f"   Message: {e}")

if __name__ == "__main__":
    asyncio.run(test_api())