import logging
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp
from urllib.parse import urlparse

# Logging yoqish (xatoliklarni ko'rish uchun)
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Sizning bot tokeningiz (BotFatherdan olingan)
TOKEN = '8247363874:AAGoVgAqzOYlIC1QXnsJ0sBeBIAv7iAwrnw'  # Masalan: '123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11'

# Cookies fayli (private uchun) – o'zingizning brauzerdan export qiling (masalan, 'cookies.txt')
COOKIES_FILE = 'cookies.txt'  # Fayl mavjud bo'lsa, private yuklash yoqiladi

# Proxy (agar kerak bo'lsa, masalan: 'http://proxy:port')
PROXY = None  # Masalan: 'http://127.0.0.1:8080' – commentdan chiqaring va o'zgartiring

def is_image_url(url):
    """Havola rasm ekanligini tekshirish"""
    parsed = urlparse(url)
    ext = os.path.splitext(parsed.path)[1].lower()
    return ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']

async def download_and_send(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str):
    try:
        # Umumiy yuklash opsiyalari
        ydl_opts = {
            'format': 'best[height<=720]',  # Video uchun eng yaxshi sifat (720p gacha)
            'outtmpl': '%(title)s.%(ext)s',  # Fayl nomi
            'sleep_interval': 2,  # Rate-limit uchun 2 soniya kutish
            'max_sleep_interval': 5,
        }
        
        # Cookies qo'shish (private uchun)
        if os.path.exists(COOKIES_FILE):
            ydl_opts['cookiefile'] = COOKIES_FILE
            logger.info("Cookies yuklandi – private kontent mumkin.")
        
        # Proxy qo'shish
        if PROXY:
            ydl_opts['proxy'] = PROXY
            logger.info(f"Proxy ishlatilmoqda: {PROXY}")
        
        # Agar rasm bo'lsa, rasm opsiyalari
        if is_image_url(url):
            ydl_opts['format'] = 'best'  # Rasm uchun eng yaxshisi
            ydl_opts['writethumbnail'] = False  # Faqat rasm
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            # Fayl hajmini tekshirish (Telegram 50MB gacha)
            file_size = os.path.getsize(filename)
            if file_size > 50 * 1024 * 1024:  # 50MB
                os.remove(filename)
                await update.message.reply_text("Fayl hajmi 50MB dan katta – qisqartirib yuklashni sinab ko'ring.")
                return
            
            # Rasm yoki video yuborish
            caption = f"Yuklandi! 🎥 {info.get('title', 'Noma\'lum')} | Hajm: {file_size / 1024 / 1024:.1f} MB"
            if is_image_url(url) or 'image' in info.get('ext', '').lower():
                with open(filename, 'rb') as img_file:
                    await update.message.reply_photo(photo=img_file, caption=caption)
            else:
                with open(filename, 'rb') as video_file:
                    await update.message.reply_video(video=video_file, caption=caption)
            
            os.remove(filename)  # Faylni o'chirish (joy tejash uchun)
            
    except Exception as e:
        logger.error(f"Yuklash xatosi: {str(e)}")
        await update.message.reply_text(f"Xato: {str(e)}\n\nMaslahatlar:\n- Havola to'g'ri ekanligini tekshiring (VK, Instagram, YouTube).\n- Private uchun cookies.txt faylini qo'shing.\n- Proxy kerak bo'lsa, kodda o'zgartiring.")

# Start buyrug'i
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
Salom! Men video va rasm yuklovchi botman. Qo'llab-quvvatlanadigan saytlar: VK, VK Video, Instagram, YouTube, TikTok, Facebook va 1000+ boshqa.

**Qanday ishlatish?**
1. `/start` – Bu xabarni ko'ring.
2. Havolani yuboring (masalan: https://instagram.com/p/ABC123).
3. Bot yuklab, chatga yuboradi.

**Qo'shimcha imkoniyatlar:**
- **Rasm/Video**: Avtomatik aniqlaydi.
- **Private kontent**: Brauzerdan cookies.txt export qiling (Netscape formatda) va bot papkasiga qo'ying.
- **Proxy**: Kodda PROXY o'zgaruvchisini o'zgartiring.
- **Cheklovlar**: Fayl 50MB gacha, rate-limit uchun kutish bor.

Agar xato bo'lsa, `/help` yuboring.
    """
    await update.message.reply_text(help_text)

# Help buyrug'i
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)  # Start bilan bir xil

# Havola kelganda
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if url.startswith('http'):
        await update.message.reply_text("Yuklanmoqda... ⏳ (1-30 soniya kutish mumkin)")
        await download_and_send(update, context, url)
    else:
        await update.message.reply_text("Iltimos, haqiqiy havola yuboring (http:// yoki https:// bilan boshlanishi kerak).")

def main():
    # Application yaratish
    application = Application.builder().token(TOKEN).build()

    # Handlerlar qo'shish
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Botni ishga tushirish
    logger.info("Bot ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
