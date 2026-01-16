import aiohttp
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class CryptoPayment:
    """Упрощенная система оплаты через Crypto Pay API"""
    
    def __init__(self, token: str, is_testnet: bool = True):
        self.token = token
        self.base_url = "https://testnet-pay.crypt.bot/api" if is_testnet else "https://pay.crypt.bot/api"
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def create_invoice(self, amount: float, currency: str = "USDT", 
                           description: str = "") -> Optional[Dict[str, Any]]:
        """
        Создать счет на оплату
        
        :param amount: Сумма
        :param currency: Валюта (USDT, BTC, ETH, etc.)
        :param description: Описание
        :return: Данные счета или None
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        url = f"{self.base_url}/createInvoice"
        params = {
            "asset": currency,
            "amount": str(amount),
            "description": description,
            "hidden_message": "Оплата в Crypto Empire Pro",
            "paid_btn_name": "callback",
            "paid_btn_url": "https://t.me/CryptoEmpireProBot",
            "allow_comments": False,
            "allow_anonymous": False,
        }
        
        headers = {
            "Crypto-Pay-API-Token": self.token
        }
        
        try:
            async with self.session.post(url, params=params, headers=headers) as response:
                data = await response.json()
                
                if data.get("ok"):
                    invoice = data["result"]
                    return {
                        "invoice_id": invoice["invoice_id"],
                        "pay_url": invoice["pay_url"],
                        "amount": invoice["amount"],
                        "currency": invoice["asset"],
                        "status": invoice["status"],
                        "created_at": datetime.now(),
                        "description": description
                    }
                else:
                    logger.error(f"Ошибка создания счета: {data.get('error', 'Unknown error')}")
                    return None
                    
        except Exception as e:
            logger.error(f"Ошибка при создании счета: {e}")
            return None
    
    async def check_invoice(self, invoice_id: int) -> Optional[Dict[str, Any]]:
        """
        Проверить статус счета
        
        :param invoice_id: ID счета
        :return: Данные счета или None
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        url = f"{self.base_url}/getInvoices"
        params = {
            "invoice_ids": str(invoice_id),
            "count": 1
        }
        
        headers = {
            "Crypto-Pay-API-Token": self.token
        }
        
        try:
            async with self.session.get(url, params=params, headers=headers) as response:
                data = await response.json()
                
                if data.get("ok") and data.get("result", {}).get("items"):
                    invoice = data["result"]["items"][0]
                    return {
                        "invoice_id": invoice["invoice_id"],
                        "status": invoice["status"],  # active, paid, expired
                        "paid_at": invoice.get("paid_at"),
                        "amount": invoice["amount"],
                        "currency": invoice["asset"]
                    }
                else:
                    return None
                    
        except Exception as e:
            logger.error(f"Ошибка при проверке счета: {e}")
            return None
    
    async def get_balance(self) -> Optional[Dict[str, float]]:
        """
        Получить баланс приложения
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        url = f"{self.base_url}/getBalance"
        headers = {
            "Crypto-Pay-API-Token": self.token
        }
        
        try:
            async with self.session.get(url, headers=headers) as response:
                data = await response.json()
                
                if data.get("ok"):
                    return {item["asset_code"]: float(item["available"]) for item in data["result"]}
                else:
                    return None
                    
        except Exception as e:
            logger.error(f"Ошибка получения баланса: {e}")
            return None

# Создаем глобальный экземпляр (будет инициализирован в main.py)
crypto_payment = None