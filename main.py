import random
import logging
from threading import Thread
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# 🔔 APNA BOT TOKEN YAHAN DAALO
TOKEN = "8897500740:AAEfffWwqfVT17p5SQJe4Q6kmSoPWkYNhZ8"

# 🎬 CRICKET STARS CUSTOM GIF LINKS
GIF_GILL_1RUN = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/LmgQ0LQ5HQJlQIVpEG/giphy.gif"
GIF_DHONI_2RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3ohhwA21cKyvVDC17W/giphy.gif"
GIF_RAHUL_3RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/26AHON4ED2S2b1b3O/giphy.gif"
GIF_ROHIT_FOUR = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3o7qE1YN7aBOFPRw8E/giphy.gif"
GIF_FIVE_RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3o7qE1YN7aBOFPRw8E/giphy.gif"
GIF_KOHLI_SIX = "https://i.giphy.com/media/l0HlU5bNczbZtUf3O/giphy.gif"
GIF_BUMRAH_OUT = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/A7ZVfC2fWGn16/giphy.gif"

groups = {}  
user_to_group = {} 

# --- FLASK SERVER SETUP FOR HOSTING ---
flask_app = Flask('')

@flask_app.route('/')
def home(): 
    return "Sorya Cricket Bot is Online!"

def run_flask(): 
    flask_app.run(host='0.0.0.0', port=8080)

def keep_alive(): 
    Thread(target=run_flask).start()

def init_game(group_id):
    groups[group_id] = {
        "players": [],      
        "status": "lobby",  
        "striker_idx": 0,
        "bowler_idx": 1,
        "innings": 1,
        "target": None,
        "team_score": 0,
        "current_batsman_score": 0,
        "current_ball": None,
        "toss_winner": None
    }

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    if chat_type == "private":
        await update.message.reply_text("👋 Bhai, meko kisi Telegram Group me add karo aur wahan `/start` likho!")
        return
        
    group_id = update.effective_chat.id
    init_game(group_id)
    
    keyboard = [[InlineKeyboardButton("Join Game ⚡", callback_data=f"join_{group_id}")],
                [InlineKeyboardButton("Start Match 🚀", callback_data=f"startmatch_{group_id}")]]
    
    await update.message.reply_text(
        "🏏 *Welcome to SORYA CRICKET BOT!* 🏏\n\n"
        "Multiplayer match ke liye kam se kam 2 aur max 10 players Join karein.",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user
    
    if data.startswith("join_"):
        g_id = int(data.split("_")[1])
        if g_id not in groups: return
        if any(p['id'] == user.id for p in groups[g_id]["players"]): return
        if len(groups[g_id]["players"]) >= 10: return
            
        groups[g_id]["players"].append({"id": user.id, "name": user.first_name, "runs": 0, "wickets": 0})
        user_to_group[user.id] = g_id
        await context.bot.send_message(chat_id=g_id, text=f"✅ *{user.first_name}* ne match join kar liya! ({len(groups[g_id]['players'])}/10)")

    elif data.startswith("startmatch_"):
        g_id = int(data.split("_")[1])
        game = groups.get(g_id)
        if not game or game["status"] != "lobby": return
        if len(game["players"]) < 2:
            await context.bot.send_message(chat_id=g_id, text="❌ Kam se kam 2 players chahiye!")
            return
            
        game["status"] = "toss"
        p1 = game["players"][0]["name"]
        keyboard = [[InlineKeyboardButton("Heads 🪙", callback_data=f"toss_h_{g_id}"),
                     InlineKeyboardButton("Tails 🪙", callback_data=f"toss_t_{g_id}")]]
        await context.bot.send_message(chat_id=g_id, text=f"🪙 Toss Time! Captain *{p1}* chuno Heads ya Tails:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data.startswith("toss_"):
        parts = data.split("_")
        choice = parts[1]
        g_id = int(parts[2])
        game = groups[g_id]
        if game["status"] != "toss": return
        
        result = random.choice(["h", "t"])
        if choice == result:
            game["toss_winner"] = game["players"][0]['id']
            win_name = game["players"][0]['name']
            keyboard = [[InlineKeyboardButton("Batting 🏏", callback_data=f"choice_bat_{g_id}"),
                         InlineKeyboardButton("Bowling 🥎", callback_data=f"choice_bowl_{g_id}")]]
            await context.bot.send_message(chat_id=g_id, text=f"🎉 *{win_name}* Toss jeet gaye! Kya chuna?", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await context.bot.send_message(chat_id=g_id, text=f"😢 Bot ne toss jeeta aur *BATTING* chuni!")
            game["striker_idx"] = 1
            game["bowler_idx"] = 0
            game["status"] = "playing"
            await start_new_delivery(g_id, context)

    elif data.startswith("choice_"):
        parts = data.split("_")
        decision = parts[1]
        g_id = int(parts[2])
        game = groups[g_id]
        
        if decision == "bat":
            game["striker_idx"] = 0
            game["bowler_idx"] = 1
        else:
            game["striker_idx"] = 1
            game["bowler_idx"] = 0
            
        game["status"] = "playing"
        await start_new_delivery(g_id, context)

    elif data.startswith("dmbowl_"):
        run = int(data.split("_")[1])
        u_id = user.id
        if u_id not in user_to_group: return
        g_id = user_to_group[u_id]
        game = groups[g_id]
        bowler = game["players"][game["bowler_idx"]]
        batsman = game["players"][game["striker_idx"]]
        
        if u_id != bowler["id"] or game["current_ball"] is not None: return
        
        game["current_ball"] = run
        await query.edit_message_text(f"🥎 Ball Delivered successfully!")
        
        keyboard_bat = [[InlineKeyboardButton(str(i), callback_data=f"grpbat_{i}_{g_id}") for i in range(1, 7)]]
        
        inning_text = f"1st Innings" if game["target"] is None else f"2nd Innings (Target: {game['target']})"
        scoreboard = (
            f"📊 *LIVE SCOREBOARD ({inning_text})*\n"
            f"🏏 Batsman: *{batsman['name']}*\n"
            f"🥎 Bowler: *{bowler['name']}*\n\n"
            f"💰 *Team Total:* {game['team_score']} runs\n"
            f"⚡ *Bowler ne ball phenk di hai!* Batsman niche diye buttons se shot khelein 👇"
        )
        await context.bot.send_message(chat_id=g_id, text=scoreboard, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard_bat))

    elif data.startswith("grpbat_"):
        parts = data.split("_")
        u_shot = int(parts[1])
        g_id = int(parts[2])
        game = groups[g_id]
        
        batsman = game["players"][game["striker_idx"]]
        bowler = game["players"][game["bowler_idx"]]
        
        if user.id != batsman["id"]: return
        b_ball = game["current_ball"]
        if b_ball is None: return
        
        game["current_ball"] = None
        
        try:
            await query.delete_message()
        except:
            pass

        if b_ball == u_shot:
            bowler["wickets"] += 1
            
            try:
                await context.bot.send_animation(
                    chat_id=g_id, 
                    animation=GIF_BUMRAH_OUT, 
                    caption=f"🎯 *BOOM BOOM BUMRAH OUT!!!* 🎯\n\n👤 {batsman['name']} chuna: {u_shot} | 🥎 {bowler['name']} chuna: {b_ball}\n\n🏏 *{batsman['name']}* clean bowled ho gaye!"
                )
            except Exception as e:
                logging.error(f"GIF Error: {e}")
                await context.bot.send_message(
                    chat_id=g_id,
                    text=f"🎯 *BOOM BOOM BUMRAH OUT!!!* 🎯\n\n👤 {batsman['name']} chuna: {u_shot} | 🥎 {bowler['name']} chuna: {b_ball}\n\n🏏 *{batsman['name']}* clean bowled ho gaye!"
                )
            
            if game["innings"] == 1:
                game["innings"] = 2
                game["target"] = game["team_score"] + 1
                game["team_score"] = 0
                game["striker_idx"], game["bowler_idx"] = game["bowler_idx"], game["striker_idx"]
                await context.bot.send_message(chat_id=g_id, text=f"🎯 *Target Set:* {game['target']} runs.\nAb roles reverse! Next innings shuru.")
                await start_new_delivery(g_id, context)
            else:
                await declare_winner(g_id, context)
        else:
            game["team_score"] += u_shot
            batsman["runs"] += u_shot
            
            shot_msg = ""
            selected_gif = None
            
            if u_shot == 6:
                shot_msg = f"🚀 *VIRAT KOHLI CLASSIC SIXER!!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_KOHLI_SIX
            elif u_shot == 5:
                shot_msg = f"🔥 *Overthrow! 5 Runs mil gaye!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_FIVE_RUNS
            elif u_shot == 4:
                shot_msg = f"4️⃣ *ROHIT SHARMA HITMAN FOUR!!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_ROHIT_FOUR
            elif u_shot == 3:
                shot_msg = f"🏃‍♂️ *KL RAHUL Classy 3 Runs!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_RAHUL_3RUNS
            elif u_shot == 2:
                shot_msg = f"⚡ *THALA DHONI Double! Fast running!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_DHONI_2RUNS
            elif u_shot == 1:
                shot_msg = f"🏏 *SHUBMAN GILL Single taken!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_GILL_1RUN
                
            try:
                await context.bot.send_animation(chat_id=g_id, animation=selected_gif, caption=shot_msg, parse_mode="Markdown")
            except Exception as e:
                logging.error(f"GIF Error: {e}")
                await context.bot.send_message(chat_id=g_id, text=shot_msg, parse_mode="Markdown")
                
            if game["innings"] == 2 and game["team_score"] >= game["target"]:
                await declare_winner(g_id, context)
                return
                
            await start_new_delivery(g_id, context)

async def start_new_delivery(g_id, context):
    game = groups[g_id]
    bowler = game["players"][game["bowler_idx"]]
    batsman = game["players"][game["striker_idx"]]
    
    keyboard_b = [[InlineKeyboardButton(str(i), callback_data=f"dmbowl_{i}") for i in range(1, 7)]]
    try:
        await context.bot.send_message(chat_id=bowler["id"], text="🥎 Aapki Bowling hai! Ek number select karke ball daalo:", reply_markup=InlineKeyboardMarkup(keyboard_b))
        await context.bot.send_message(chat_id=g_id, text=f"⏳ *{bowler['name']}* apne DM me ball select kar rahe hain... Batsman *{batsman['name']}* taiyar raho!")
    except:
        await context.bot.send_message(chat_id=g_id, text=f"⚠️ @{bowler['name']} please bot ko personal chat me jaakar `/start` karo!")

async def declare_winner(g_id, context):
    game = groups[g_id]
    game["status"] = "finished"
    potm = max(game["players"], key=lambda x: x["runs"] + (x["wickets"] * 15))
    
    text = (
        f"🏆 *MATCH OVER! CONGRATULATIONS!* 🏆\n\n"
        f"🌟 *PLAYER OF THE MATCH:* {potm['name']} 👑\n"
        f"🏏 Total Runs: {potm['runs']}\n"
        f"🥎 Wickets taken: {potm['wickets']}\n\n"
        f"Naya game lagane ke liye dubara `/start` type karein!"
    )
    await context.bot.send_message(chat_id=g_id, text=text, parse_mode="Markdown")

def main():
    keep_alive()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    print("⚡ Sorya Cricket Bot is active...")
    app.run_polling()

if __name__ == '__main__':
    main()
  import random
import logging
from threading import Thread
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# 🔔 APNA BOT TOKEN YAHAN DAALO
TOKEN = "TUMHARA_TELEGRAM_BOT_TOKEN"

# 🎬 CRICKET STARS CUSTOM GIF LINKS
GIF_GILL_1RUN = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/LmgQ0LQ5HQJlQIVpEG/giphy.gif"
GIF_DHONI_2RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3ohhwA21cKyvVDC17W/giphy.gif"
GIF_RAHUL_3RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/26AHON4ED2S2b1b3O/giphy.gif"
GIF_ROHIT_FOUR = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3o7qE1YN7aBOFPRw8E/giphy.gif"
GIF_FIVE_RUNS = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3o7qE1YN7aBOFPRw8E/giphy.gif"
GIF_KOHLI_SIX = "https://i.giphy.com/media/l0HlU5bNczbZtUf3O/giphy.gif"
GIF_BUMRAH_OUT = "https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Bnd2x5NjV4Y2x5d2t5dDZ1cDJ2Nm15OHc1b2pqd3BmdW83cXJlayZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/A7ZVfC2fWGn16/giphy.gif"

groups = {}  
user_to_group = {} 

# --- FLASK SERVER SETUP FOR HOSTING ---
flask_app = Flask('')

@flask_app.route('/')
def home(): 
    return "Sorya Cricket Bot is Online!"

def run_flask(): 
    flask_app.run(host='0.0.0.0', port=8080)

def keep_alive(): 
    Thread(target=run_flask).start()

def init_game(group_id):
    groups[group_id] = {
        "players": [],      
        "status": "lobby",  
        "striker_idx": 0,
        "bowler_idx": 1,
        "innings": 1,
        "target": None,
        "team_score": 0,
        "current_batsman_score": 0,
        "current_ball": None,
        "toss_winner": None
    }

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    if chat_type == "private":
        await update.message.reply_text("👋 Bhai, meko kisi Telegram Group me add karo aur wahan `/start` likho!")
        return
        
    group_id = update.effective_chat.id
    init_game(group_id)
    
    keyboard = [[InlineKeyboardButton("Join Game ⚡", callback_data=f"join_{group_id}")],
                [InlineKeyboardButton("Start Match 🚀", callback_data=f"startmatch_{group_id}")]]
    
    await update.message.reply_text(
        "🏏 *Welcome to SORYA CRICKET BOT!* 🏏\n\n"
        "Multiplayer match ke liye kam se kam 2 aur max 10 players Join karein.",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user
    
    if data.startswith("join_"):
        g_id = int(data.split("_")[1])
        if g_id not in groups: return
        if any(p['id'] == user.id for p in groups[g_id]["players"]): return
        if len(groups[g_id]["players"]) >= 10: return
            
        groups[g_id]["players"].append({"id": user.id, "name": user.first_name, "runs": 0, "wickets": 0})
        user_to_group[user.id] = g_id
        await context.bot.send_message(chat_id=g_id, text=f"✅ *{user.first_name}* ne match join kar liya! ({len(groups[g_id]['players'])}/10)")

    elif data.startswith("startmatch_"):
        g_id = int(data.split("_")[1])
        game = groups.get(g_id)
        if not game or game["status"] != "lobby": return
        if len(game["players"]) < 2:
            await context.bot.send_message(chat_id=g_id, text="❌ Kam se kam 2 players chahiye!")
            return
            
        game["status"] = "toss"
        p1 = game["players"][0]["name"]
        keyboard = [[InlineKeyboardButton("Heads 🪙", callback_data=f"toss_h_{g_id}"),
                     InlineKeyboardButton("Tails 🪙", callback_data=f"toss_t_{g_id}")]]
        await context.bot.send_message(chat_id=g_id, text=f"🪙 Toss Time! Captain *{p1}* chuno Heads ya Tails:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data.startswith("toss_"):
        parts = data.split("_")
        choice = parts[1]
        g_id = int(parts[2])
        game = groups[g_id]
        if game["status"] != "toss": return
        
        result = random.choice(["h", "t"])
        if choice == result:
            game["toss_winner"] = game["players"][0]['id']
            win_name = game["players"][0]['name']
            keyboard = [[InlineKeyboardButton("Batting 🏏", callback_data=f"choice_bat_{g_id}"),
                         InlineKeyboardButton("Bowling 🥎", callback_data=f"choice_bowl_{g_id}")]]
            await context.bot.send_message(chat_id=g_id, text=f"🎉 *{win_name}* Toss jeet gaye! Kya chuna?", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await context.bot.send_message(chat_id=g_id, text=f"😢 Bot ne toss jeeta aur *BATTING* chuni!")
            game["striker_idx"] = 1
            game["bowler_idx"] = 0
            game["status"] = "playing"
            await start_new_delivery(g_id, context)

    elif data.startswith("choice_"):
        parts = data.split("_")
        decision = parts[1]
        g_id = int(parts[2])
        game = groups[g_id]
        
        if decision == "bat":
            game["striker_idx"] = 0
            game["bowler_idx"] = 1
        else:
            game["striker_idx"] = 1
            game["bowler_idx"] = 0
            
        game["status"] = "playing"
        await start_new_delivery(g_id, context)

    elif data.startswith("dmbowl_"):
        run = int(data.split("_")[1])
        u_id = user.id
        if u_id not in user_to_group: return
        g_id = user_to_group[u_id]
        game = groups[g_id]
        bowler = game["players"][game["bowler_idx"]]
        batsman = game["players"][game["striker_idx"]]
        
        if u_id != bowler["id"] or game["current_ball"] is not None: return
        
        game["current_ball"] = run
        await query.edit_message_text(f"🥎 Ball Delivered successfully!")
        
        keyboard_bat = [[InlineKeyboardButton(str(i), callback_data=f"grpbat_{i}_{g_id}") for i in range(1, 7)]]
        
        inning_text = f"1st Innings" if game["target"] is None else f"2nd Innings (Target: {game['target']})"
        scoreboard = (
            f"📊 *LIVE SCOREBOARD ({inning_text})*\n"
            f"🏏 Batsman: *{batsman['name']}*\n"
            f"🥎 Bowler: *{bowler['name']}*\n\n"
            f"💰 *Team Total:* {game['team_score']} runs\n"
            f"⚡ *Bowler ne ball phenk di hai!* Batsman niche diye buttons se shot khelein 👇"
        )
        await context.bot.send_message(chat_id=g_id, text=scoreboard, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard_bat))

    elif data.startswith("grpbat_"):
        parts = data.split("_")
        u_shot = int(parts[1])
        g_id = int(parts[2])
        game = groups[g_id]
        
        batsman = game["players"][game["striker_idx"]]
        bowler = game["players"][game["bowler_idx"]]
        
        if user.id != batsman["id"]: return
        b_ball = game["current_ball"]
        if b_ball is None: return
        
        game["current_ball"] = None
        
        try:
            await query.delete_message()
        except:
            pass

        if b_ball == u_shot:
            bowler["wickets"] += 1
            
            try:
                await context.bot.send_animation(
                    chat_id=g_id, 
                    animation=GIF_BUMRAH_OUT, 
                    caption=f"🎯 *BOOM BOOM BUMRAH OUT!!!* 🎯\n\n👤 {batsman['name']} chuna: {u_shot} | 🥎 {bowler['name']} chuna: {b_ball}\n\n🏏 *{batsman['name']}* clean bowled ho gaye!"
                )
            except Exception as e:
                logging.error(f"GIF Error: {e}")
                await context.bot.send_message(
                    chat_id=g_id,
                    text=f"🎯 *BOOM BOOM BUMRAH OUT!!!* 🎯\n\n👤 {batsman['name']} chuna: {u_shot} | 🥎 {bowler['name']} chuna: {b_ball}\n\n🏏 *{batsman['name']}* clean bowled ho gaye!"
                )
            
            if game["innings"] == 1:
                game["innings"] = 2
                game["target"] = game["team_score"] + 1
                game["team_score"] = 0
                game["striker_idx"], game["bowler_idx"] = game["bowler_idx"], game["striker_idx"]
                await context.bot.send_message(chat_id=g_id, text=f"🎯 *Target Set:* {game['target']} runs.\nAb roles reverse! Next innings shuru.")
                await start_new_delivery(g_id, context)
            else:
                await declare_winner(g_id, context)
        else:
            game["team_score"] += u_shot
            batsman["runs"] += u_shot
            
            shot_msg = ""
            selected_gif = None
            
            if u_shot == 6:
                shot_msg = f"🚀 *VIRAT KOHLI CLASSIC SIXER!!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_KOHLI_SIX
            elif u_shot == 5:
                shot_msg = f"🔥 *Overthrow! 5 Runs mil gaye!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_FIVE_RUNS
            elif u_shot == 4:
                shot_msg = f"4️⃣ *ROHIT SHARMA HITMAN FOUR!!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_ROHIT_FOUR
            elif u_shot == 3:
                shot_msg = f"🏃‍♂️ *KL RAHUL Classy 3 Runs!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_RAHUL_3RUNS
            elif u_shot == 2:
                shot_msg = f"⚡ *THALA DHONI Double! Fast running!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_DHONI_2RUNS
            elif u_shot == 1:
                shot_msg = f"🏏 *SHUBMAN GILL Single taken!* (Bowler ne daala: {b_ball})"
                selected_gif = GIF_GILL_1RUN
                
            try:
                await context.bot.send_animation(chat_id=g_id, animation=selected_gif, caption=shot_msg, parse_mode="Markdown")
            except Exception as e:
                logging.error(f"GIF Error: {e}")
                await context.bot.send_message(chat_id=g_id, text=shot_msg, parse_mode="Markdown")
                
            if game["innings"] == 2 and game["team_score"] >= game["target"]:
                await declare_winner(g_id, context)
                return
                
            await start_new_delivery(g_id, context)

async def start_new_delivery(g_id, context):
    game = groups[g_id]
    bowler = game["players"][game["bowler_idx"]]
    batsman = game["players"][game["striker_idx"]]
    
    keyboard_b = [[InlineKeyboardButton(str(i), callback_data=f"dmbowl_{i}") for i in range(1, 7)]]
    try:
        await context.bot.send_message(chat_id=bowler["id"], text="🥎 Aapki Bowling hai! Ek number select karke ball daalo:", reply_markup=InlineKeyboardMarkup(keyboard_b))
        await context.bot.send_message(chat_id=g_id, text=f"⏳ *{bowler['name']}* apne DM me ball select kar rahe hain... Batsman *{batsman['name']}* taiyar raho!")
    except:
        await context.bot.send_message(chat_id=g_id, text=f"⚠️ @{bowler['name']} please bot ko personal chat me jaakar `/start` karo!")

async def declare_winner(g_id, context):
    game = groups[g_id]
    game["status"] = "finished"
    potm = max(game["players"], key=lambda x: x["runs"] + (x["wickets"] * 15))
    
    text = (
        f"🏆 *MATCH OVER! CONGRATULATIONS!* 🏆\n\n"
        f"🌟 *PLAYER OF THE MATCH:* {potm['name']} 👑\n"
        f"🏏 Total Runs: {potm['runs']}\n"
        f"🥎 Wickets taken: {potm['wickets']}\n\n"
        f"Naya game lagane ke liye dubara `/start` type karein!"
    )
    await context.bot.send_message(chat_id=g_id, text=text, parse_mode="Markdown")

def main():
    keep_alive()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    print("⚡ Sorya Cricket Bot is active...")
    app.run_polling()

if __name__ == '__main__':
    main()
          
