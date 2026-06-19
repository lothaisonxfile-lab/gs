import telebot
from telebot.types import ChatPermissions
import time
import re
from datetime import datetime
import pytz

# --- CẤU HÌNH THÔNG TIN ---
TOKEN = "8865792369:AAFC_FLWdPGkcM7tC7HNt60ZBOxW9QYRRvg"  # Tuyệt đối không chia sẻ mã này cho ai khác!
OWNER_ID = 8699149343  # ID Đại ca của bạn

bot = telebot.TeleBot(TOKEN)

# Bộ nhớ lưu trữ dữ liệu
allowed_groups = set()     # Danh sách ID các nhóm được phép dùng bot
user_join_group_db = {}    # Ghi nhận thời gian nhắn tin đầu tiên trong nhóm
k1_blacklist = set()       # Danh sách đen cấm vào lại vĩnh viễn

# Hàm hỗ trợ ước tính thời gian tạo tài khoản Telegram dựa trên ID
def estimate_telegram_reg_date(user_id):
    if user_id < 50000000: return "Trước năm 2014"
    elif user_id < 150000000: return "Khoảng năm 2014 - 2015"
    elif user_id < 300000000: return "Khoảng năm 2016"
    elif user_id < 500000000: return "Khoảng năm 2017"
    elif user_id < 750000000: return "Khoảng năm 2018"
    elif user_id < 1000000000: return "Khoảng năm 2019"
    elif user_id < 1600000000: return "Khoảng năm 2020 - 2021"
    elif user_id < 5200000000: return "Khoảng năm 2022 - 2023"
    elif user_id < 6500000000: return "Khoảng năm 2024"
    elif user_id < 7500000000: return "Khoảng năm 2025"
    else: return "Khoảng đầu năm 2026 đến nay"

# Hàm phụ lấy thông tin người dùng từ Tag hoặc Reply tin nhắn
def get_target_full_info(message):
    if message.reply_to_message:
        return message.reply_to_message.from_user
    args = message.text.split()
    if len(args) > 1 and message.entities:
        for ent in message.entities:
            if ent.type == 'text_mention':
                return ent.user
    return message.from_user

# Hàm phụ lấy ID mục tiêu từ Tag hoặc Reply tin nhắn phục vụ lệnh /mvp, /k1
def get_target_user(message):
    if message.reply_to_message:
        return message.reply_to_message.from_user.id, message.reply_to_message.from_user.first_name
    args = message.text.split()
    if len(args) > 1 and message.entities:
        for ent in message.entities:
            if ent.type == 'text_mention':
                return ent.user.id, ent.user.first_name
    bot.reply_to(message, "❌ Vui lòng reply tin nhắn hoặc tag đối tượng cần xử lý.")
    return None, None

# Hàm tính toán thời gian phạt linh hoạt (Phút, Ngày, Năm)
def parse_mvp_duration(text):
    match = re.search(r'(\d+)\s*(m|d|y)?', text.lower())
    if not match:
        return 2160, "36 phút (Mặc định)"
    value = int(match.group(1))
    unit = match.group(2)
    if unit == 'd': 
        seconds = value * 24 * 60 * 60
        time_text = f"{value} ngày"
    elif unit == 'y': 
        if value > 36: value = 36 
        seconds = value * 365 * 24 * 60 * 60
        time_text = f"{value} năm"
    else: 
        seconds = value * 60
        time_text = f"{value} phút"
    max_seconds = 36 * 365 * 24 * 60 * 60
    if seconds > max_seconds:
        seconds = max_seconds
        time_text = "36 năm (Tối đa)"
    return seconds, time_text

# ================= CHẶN SÚT TỰ ĐỘNG KHI CÓ K1 QUAY LẠI =================
@bot.message_handler(content_types=['new_chat_members'])
def handle_new_member(message):
    chat_id = message.chat.id
    if chat_id not in allowed_groups: return
    for member in message.new_chat_members:
        if member.id in k1_blacklist:
            try:
                bot.ban_chat_member(chat_id, member.id)
                bot.unban_chat_member(chat_id, member.id)
                bot.send_message(chat_id, f"☣️ **Phản dame tự động**: Tài khoản `{member.id}` nằm trong danh sách cấm vĩnh viễn của Đại ca!")
            except: pass

# ================= LỆNH /start (CHỈ CHAT RIÊNG MỚI DÙNG ĐƯỢC) =================
@bot.message_handler(commands=['start'])
def cmd_start(message):
    if message.chat.type != 'private': return
    if message.from_user.id == OWNER_ID:
        bot.reply_to(message, "👑 Em chào Đại ca tối cao! Gõ `/help` để xem hướng dẫn.")
    else:
        bot.reply_to(message, "👋 Xin chào! Tôi là bot quản trị của Đại ca.")

# ================= LỆNH /help (CHỈ CHAT RIÊNG MỚI DÙNG ĐƯỢC) =================
@bot.message_handler(commands=['help'])
def cmd_help(message):
    if message.chat.type != 'private': return
    if message.from_user.id != OWNER_ID: return
    help_text = (
        "👑 **DANH SÁCH LỆNH** 👑\n\n"
        "💬 **Trong Nhóm:**\n"
        "👉 `/add` / `/badd` - Bật/Tắt nhóm\n"
        "👉 `/h` - Xem giờ Việt Nam hiện tại\n"
        "👉 `/if` - Xem thông tin cá nhân\n"
        "👉 `/br` / `/mbr` - Cứu người bị ban/mute\n"
        "👉 `/mvp` - Khóa mõm tối cao\n"
        "👉 `/k1` - Cấm vào lại vĩnh viễn\n\n"
        "🔐 **Trong Chat riêng:**\n"
        "👉 `/tk1` / `/vl` / `/vl1` - Quản trị từ xa"
    )
    bot.reply_to(message, help_text, parse_mode="Markdown")

# ================= LỆNH NHÓM CHAT =================
@bot.message_handler(commands=['add'])
def cmd_add_group(message):
    if message.chat.type == 'private' or message.from_user.id != OWNER_ID: return
    allowed_groups.add(message.chat.id)
    bot.reply_to(message, "✅ **Kích hoạt thành công**!")

@bot.message_handler(commands=['badd'])
def cmd_badd_group(message):
    if message.chat.type == 'private' or message.from_user.id != OWNER_ID: return
    if message.chat.id in allowed_groups: allowed_groups.remove(message.chat.id)
    bot.reply_to(message, "🚫 **Hủy kích hoạt**!")

@bot.message_handler(commands=['h'])
def cmd_get_time(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups: return
    tz_vietnam = pytz.timezone('Asia/Ho_Chi_Minh')
    formatted_time = datetime.now(tz_vietnam).strftime("%Hh %Mp %Ss ngày %d th %m năm %Y")
    bot.reply_to(message, f"⏰ **Thời gian hiện tại:**\n👉 `{formatted_time}`")

@bot.message_handler(commands=['br'])
def cmd_br_group(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups or message.from_user.id != OWNER_ID: return
    args = message.text.split()
    if len(args) < 3: return bot.reply_to(message, "⚠️ Cú pháp: `/br [ID] [ID_Nhóm]`")
    try:
        t_id, g_id = int(args[1]), int(args[2])
        bot.unban_chat_member(g_id, t_id)
        time.sleep(0.5)
        try: 
            bot.add_chat_member(g_id, t_id)
            bot.reply_to(message, "🎯 Thành công!")
        except:
            link = bot.create_chat_invite_link(g_id, member_limit=1, expire_date=int(time.time()) + 600)
            bot.reply_to(message, f"🔓 Gửi link cho họ: {link.invite_link}")
    except: pass

@bot.message_handler(commands=['mbr'])
def cmd_mbr_group(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups or message.from_user.id != OWNER_ID: return
    args = message.text.split()
    if len(args) < 3: return bot.reply_to(message, "⚠️ Cú pháp: `/mbr [ID] [ID_Nhóm]`")
    try:
        t_id, g_id = int(args[1]), int(args[2])
        bot.restrict_chat_member(g_id, t_id, permissions=ChatPermissions(
            can_send_messages=True, 
            can_send_media_messages=True, 
            can_send_other_messages=True, 
            can_add_web_page_previews=True
        ))
        if t_id == OWNER_ID: 
            bot.promote_chat_member(g_id, OWNER_ID, can_change_info=True, can_delete_messages=True, can_restrict_members=True, can_promote_members=True)
        bot.reply_to(message, "🔊 Mở khóa thành công!")
    except: pass

@bot.message_handler(commands=['if'])
def cmd_info(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups: return
    chat_id = message.chat.id
    user = get_target_full_info(message)
    tg_id = user.id
    f_name = user.first_name if user.first_name else "Không có"
    l_name = user.last_name if user.last_name else "Không có"
    join_ts = user_join_group_db.get(chat_id, {}).get(tg_id, time.time())
    join_date = datetime.fromtimestamp(join_ts).strftime('%d/%m/%Y %H:%M')
    info_text = f"🔍 **THÔNG TIN** 🔍\n\n🆔 **ID**: `{tg_id}`\n👤 **Tên**: {f_name}\n📛 **Họ**: {l_name}\n📅 **Vào nhóm**: {join_date}\n🚀 **Tạo Telegram**: {estimate_telegram_reg_date(tg_id)}"
    bot.reply_to(message, info_text, parse_mode="Markdown")

@bot.message_handler(commands=['mvp'])
def cmd_mvp(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups or message.from_user.id != OWNER_ID: return
    chat_id = message.chat.id
    target_id, target_name = get_target_user(message)
    if not target_id or target_id == bot.get_me().id: return
    seconds, time_display = parse_mvp_duration(message.text)
    try:
        bot.promote_chat_member(chat_id, target_id, can_post_messages=False, can_restrict_members=False)
        time.sleep(1)
        bot.restrict_chat_member(chat_id, target_id, until_date=int(time.time() + seconds), permissions=ChatPermissions(can_send_messages=False))
        bot.reply_to(message, f"⚡ **MVP**: Đã khóa mõm `{target_name}` trong `{time_display}`!")
    except: pass

@bot.message_handler(commands=['k1'])
def cmd_k1(message):
    if message.chat.type == 'private' or message.chat.id not in allowed_groups or message.from_user.id != OWNER_ID: return
    chat_id = message.chat.id
    target_id, target_name = get_target_user(message)
    if not target_id or target_id == OWNER_ID: return
    try:
        bot.promote_chat_member(chat_id, target_id, can_post_messages=False, can_restrict_members=False)
        k1_blacklist.add(target_id)
        bot.ban_chat_member(chat_id, target_id)
        bot.unban_chat_member(chat_id, target_id)
        bot.reply_to(message, f"💀 **Hủy Diệt**: Đã cấm vĩnh viễn `{target_name}`!")
    except: pass

# ================= QUẢN TRỊ CHAT RIÊNG =================
@bot.message_handler(commands=['tk1'])
def cmd_tat_k1(message):
    if message.chat.type != 'private' or message.from_user.id != OWNER_ID: return
    args = message.text.split()
    if len(args) < 3: return bot.reply_to(message, "⚠️ Cú pháp: `/tk1 [ID] [ID_Nhóm]`")
    try:
        t_id, g_id = int(args[1]), int(args[2])
# ================= KÍCH HOẠT HOẠT ĐỘNG BOT =================
if __name__ == "__main__":
    # Tạo hiệu ứng thông báo khi bắt đầu chạy
    print("\n" + "="*50)
    print("🚀 BOT VIP ĐANG CHẠY... CHÚC ĐẠI CA TRẢI NGHIỆM VUI VẺ!")
    print("📱 Hệ thống quản trị từ xa đã được kích hoạt.")
    print("="*50 + "\n")
    
    try:
        # Kích hoạt bot chạy vô hạn
        bot.infinity_polling()
        
    except Exception as e:
        # Nếu không chạy được, hệ thống sẽ in thông báo lỗi rõ ràng ra màn hình Termux
        print("\n" + "!"*50)
        print("❌ LỖI RỒI ĐẠI CA ƠI! BOT KHÔNG THỂ KHỞI CHẠY.")
        print(f"🔍 Chi tiết lỗi: {e}")
        print("💡 Gợi ý: Hãy kiểm tra lại mã Token hoặc kết nối mạng của thiết bị.")
        print("!"*50 + "\n")
