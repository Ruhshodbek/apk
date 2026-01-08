import flet as ft
import requests
from datetime import datetime, timedelta
import time 

# --- API ULANISHLARI ---
API_LOGIN = "https://student.bstu.uz/rest/v1/auth/login"
API_ME = "https://student.bstu.uz/rest/v1/account/me"
API_SCHEDULE = "https://student.bstu.uz/rest/v1/education/schedule" 

def main(page: ft.Page):
    page.title = "BSTU Talaba"
    # --- UI sozlamalari ---
    page.window.width = 390 
    page.window.height = 844
    page.window.resizable = False 
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#f8fafc" 
    page.scroll = "adaptive"

    token = None
    user = None
    week_list = [] 

    # --- Yordamchi Funksiyalar ---

    def show_snack(text, is_error=True):
        """Xabar chiqarish funksiyasi (dizayn yaxshilandi)."""
        page.snack_bar = ft.SnackBar(
            content=ft.Text(text, color="white", weight="bold"),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_700,
            duration=4000,
            margin=10,
            behavior=ft.SnackBarBehavior.FLOATING,
            shape=ft.RoundedRectangleBorder(radius=12)
        )
        page.snack_bar.open = True
        page.update()

    # --- CHIQISH FUNKSIYASI ---
    def logout(e):
        nonlocal token, user
        token = None
        user = None
        page.controls.clear()
        page.appbar = None
        page.add(login_container)
        show_snack("Kabinetdan chiqildi.", is_error=False)
        page.update()


    # --- LOGIN FUNKSIYASI ---
    def login(e):
        nonlocal token, user
        lid = login_field.value.strip()
        pwd = pwd_field.value
        if not lid or not pwd:
            return show_snack("Login va parol kiriting!")

        original_content = login_btn.content
        
        prog = ft.ProgressRing(width=30, height=30, color="white") 
        login_btn.content = ft.Row([prog, ft.Text("Kirilmoqda...", color="white")], alignment="center", spacing=10)
        login_btn.disabled = True
        page.update()

        try:
            r = requests.post(API_LOGIN, json={"login": int(lid), "password": pwd}, timeout=15)
            data = r.json()
            if not data.get("success"):
                show_snack(data.get("error", "Login yoki parol xato"))
                return
            token = data["data"]["token"]

            me = requests.get(API_ME, headers={"Authorization": f"Bearer {token}"}).json()
            if not me.get("success"):
                show_snack("Profil yuklanmadi")
                return
            user = me["data"]
            
            show_snack("Kirish muvaffaqiyatli!", is_error=False)
            show_dashboard()

        except Exception as ex:
            show_snack(f"Internet aloqasi yoki server xatosi: {ex}")
        finally:
            login_btn.content = original_content 
            login_btn.disabled = False
            page.update()

    # ------------------------------------------------------------------------
    ## 👤 DASHBOARD
    # ------------------------------------------------------------------------
    def show_dashboard():
        page.controls.clear()
        page.appbar = ft.AppBar(
            title=ft.Text("BSTU Talaba", color="white", weight="bold"), 
            bgcolor=ft.Colors.BLUE_800, 
            center_title=True
        )
        
        user_image_url = user.get("image") 
        
        profile_image_content = ft.CircleAvatar(
            radius=35,
            content=ft.Image(
                src=user_image_url,
                fit=ft.ImageFit.COVER,
                error_content=ft.Icon(ft.Icons.ACCOUNT_CIRCLE, size=45, color=ft.Colors.GREY_500) 
            ),
            bgcolor=ft.Colors.GREY_200, 
        )

        logout_button = ft.IconButton(
            ft.Icons.LOGOUT,
            icon_color=ft.Colors.RED_500,
            icon_size=28,
            tooltip="Chiqish",
            on_click=logout
        )
        
        # --- ISMNI ALOHIDA QATORLARGA AJRATISH (YANGI QISM) ---
        # Talabaning to'liq ismi bo'shliqlar bo'yicha ajratiladi. 
        # API odatda Familiya Ism Otasining ismi formatida qaytaradi.
        full_name_parts = user["full_name"].split(' ')
        name_widgets = []

        if len(full_name_parts) >= 3:
            # Har bir qismni alohida Text widgeti va alohida qatorga joylashtiramiz
            name_widgets.append(ft.Text(full_name_parts[0], size=20, weight="bold", overflow=ft.TextOverflow.ELLIPSIS)) # Familiya
            name_widgets.append(ft.Text(full_name_parts[1], size=20, weight="bold", overflow=ft.TextOverflow.ELLIPSIS)) # Ism
            name_widgets.append(ft.Text(full_name_parts[2], size=20, weight="bold", color=ft.Colors.GREY_700, overflow=ft.TextOverflow.ELLIPSIS)) # Otasining ismi
        else:
            # Agar format notog'ri bo'lsa, uni shunchaki bitta qatorga joylash
            name_widgets.append(ft.Text(user["full_name"], size=22, weight="bold", overflow=ft.TextOverflow.ELLIPSIS))
        # --------------------------------------------------------


        profile_card = ft.Card(
            elevation=10, 
            margin=ft.margin.symmetric(horizontal=20, vertical=30),
            content=ft.Container(
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.Text("Shaxsiy kabinet", size=18, weight="w600", color=ft.Colors.BLUE_900),
                        logout_button 
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(height=10),
                    ft.Row([
                        profile_image_content, 
                        ft.Column(
                            # Yangi name_widgets ro'yxatini Column ichiga joylashtiramiz
                            name_widgets + [
                                ft.Text(user["group"]["name"], size=16, color=ft.Colors.GREY_700),
                                ft.Text(f"{user['faculty']['name']} | {user['semester']['name']}", size=14, color=ft.Colors.GREY_500)
                            ], 
                            spacing=3, 
                            expand=True
                        )
                    ], spacing=15)
                ], horizontal_alignment=ft.CrossAxisAlignment.START, spacing=10)
            )
        )

        page.add(ft.Column([
            profile_card,
            ft.Container(height=40),
            ft.ElevatedButton(
                content=ft.Row([
                    ft.Icon(ft.Icons.CALENDAR_MONTH, color="white", size=26),
                    ft.Text("Dars jadvali", size=20, weight="bold", color="white")
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                width=350, 
                height=65,
                bgcolor=ft.Colors.PURPLE_700, 
                on_click=lambda _: load_schedule(),
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=15), elevation=8)
            ),
            ft.Container(height=100) 
        ], horizontal_alignment="center", scroll="adaptive"))
        page.update()
    
    # ------------------------------------------------------------------------
    ## 📅 DARS JADVALI FUNKSIYALARI
    # ------------------------------------------------------------------------

    def load_schedule():
        page.controls.clear()
        
        schedule_view_column = ft.Column([], scroll="always", expand=True, horizontal_alignment="center")
        
        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: show_dashboard(), icon_color="white"),
            title=ft.Text("Dars jadvali", color="white", weight="bold"),
            bgcolor=ft.Colors.BLUE_800,
            center_title=True,
            actions=[ft.IconButton(ft.Icons.REFRESH, on_click=lambda _: load_schedule(), icon_color="white")]
        )
        
        loading_content = ft.Container(
            content=ft.Column([
                ft.ProgressRing(width=50, height=50, color=ft.Colors.BLUE_700),
                ft.Text("Jadval yuklanmoqda...", size=18)
            ], horizontal_alignment="center"),
            expand=True, alignment=ft.alignment.center
        )
        page.add(loading_content)
        page.update()

        try:
            headers = {"Authorization": f"Bearer {token}"}
            res = requests.get(API_SCHEDULE, headers=headers, timeout=60)
            res.raise_for_status()
            data = res.json()
            
            nonlocal week_list 
            
            if not data.get("success") or not data.get("data"):
                raise Exception("Jadval bo'sh yoki ma'lumot topilmadi")

            lessons = data["data"]

            weeks = {}
            for les in lessons:
                start = les.get("weekStartTime")
                if not start: continue 

                if start not in weeks:
                    weeks[start] = {"start": start, "end": les["weekEndTime"], "lessons": []}
                weeks[start]["lessons"].append(les)

            week_list = sorted(weeks.values(), key=lambda x: x["start"])

            if not week_list:
                raise Exception("Jadval yuklandi, ammo haftalar aniqlanmadi")

            current_ts = int(time.time())
            selected_week_ts = next(
                (w["start"] for w in week_list if w["end"] > current_ts), 
                week_list[0]["start"]
            )
            
            def format_week_name(start_ts):
                start = datetime.fromtimestamp(start_ts)
                end = start + timedelta(days=6)
                return f"{start:%d.%m} – {end:%d.%m.%Y}"
            
            dropdown = ft.Dropdown(
                options=[
                    ft.dropdown.Option(
                        str(w["start"]), 
                        format_week_name(w["start"])
                    ) for w in week_list
                ],
                value=str(selected_week_ts),
                width=350, 
                filled=True,
                label="Haftani tanlang",
                on_change=lambda e: show_week(int(e.data), dropdown, schedule_view_column)
            )

            page.controls.clear()
            page.add(ft.Column([
                ft.Container(height=20),
                ft.Card(
                    elevation=8, 
                    margin=ft.margin.symmetric(horizontal=20),
                    content=ft.Container(padding=10, content=dropdown)
                ),
                ft.Container(height=10),
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=20), 
                    content=schedule_view_column, 
                    expand=True
                )
            ], horizontal_alignment="center", expand=True))
            
            show_week(int(dropdown.value), dropdown, schedule_view_column)

        except requests.exceptions.RequestException:
            show_schedule_error("Internet aloqasi yo'q yoki serverga ulanib bo'lmadi.")
        except Exception as e:
            show_schedule_error(f"Jadvalni yuklashda xato: {e}")

    def show_schedule_error(message):
        """Xatolik xabarini ko'rsatish funksiyasi"""
        page.controls.clear()
        page.add(ft.Container(
            content=ft.Column([
                ft.Icon(ft.Icons.ERROR, size=80, color=ft.Colors.RED_500),
                ft.Text("Jadval yuklanmadi", size=20, weight="bold"),
                ft.Text(message, color=ft.Colors.GREY_600, text_align="center"),
                ft.ElevatedButton("Qayta urinish", on_click=lambda _: load_schedule(), bgcolor=ft.Colors.PURPLE_600, color="white")
            ], horizontal_alignment="center", spacing=15),
            expand=True, alignment=ft.alignment.center
        ))
        page.update()

    def show_week(start_ts, dropdown, column_control):
        """Tanlangan haftaning darslarini ko'rsatish"""
        if dropdown.value != str(start_ts):
            dropdown.value = str(start_ts)
            
        week = next((w for w in week_list if w["start"] == start_ts), None)
        lessons = week["lessons"] if week else []

        days = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]
        grouped = {d: [] for d in days}
        
        for les in lessons:
            try:
                if les.get("lesson_date"):
                    wd = datetime.fromtimestamp(les["lesson_date"]).weekday() 
                    if wd < 7:
                        grouped[days[wd]].append(les)
            except:
                continue 

        schedule_content = []
        
        if not lessons:
             schedule_content.append(ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.EVENT_BUSY, size=80, color=ft.Colors.GREY_500),
                    ft.Text("Bu haftada darslar belgilanmagan", size=18, color=ft.Colors.GREY_700, text_align="center")
                ], horizontal_alignment="center", spacing=10),
                alignment=ft.alignment.center, expand=True
            ))
        else:
            day_Colors = {
                "Dushanba": ft.Colors.BLUE_GREY_100, 
                "Seshanba": ft.Colors.LIGHT_BLUE_100, 
                "Chorshanba": ft.Colors.GREEN_100, 
                "Payshanba": ft.Colors.AMBER_100, 
                "Juma": ft.Colors.PINK_100, 
                "Shanba": ft.Colors.DEEP_PURPLE_100, 
                "Yakshanba": ft.Colors.RED_100
            }
            
            for i, day in enumerate(days):
                if not grouped[day]: continue
                
                day_ts = start_ts + i * 86400 
                day_date = datetime.fromtimestamp(day_ts).strftime("%d-%B")
                
                schedule_content.append(ft.Container(
                    margin=ft.margin.only(top=15, bottom=5), 
                    padding=ft.padding.symmetric(vertical=10, horizontal=15), 
                    bgcolor=day_Colors.get(day, ft.Colors.GREY_100), 
                    border_radius=10,
                    width=350, 
                    content=ft.Row([
                        ft.Text(f"{day}", size=20, weight="bold", color=ft.Colors.BLUE_GREY_900),
                        ft.Text(day_date, size=16, color=ft.Colors.GREY_600)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ))
                
                for les in sorted(grouped[day], key=lambda x: x["lessonPair"]["start_time"]):
                    p = les["lessonPair"]
                    s = les["subject"]["name"]
                    t = les["employee"].get("name", "O‘qituvchi yo‘q")
                    r = les.get("auditorium", {}).get("name", "Xona yo‘q")
                    tt = les["trainingType"]["name"]

                    if "Ma’ruza" in tt:
                        badge_color = ft.Colors.BLUE_700
                        icon = ft.Icons.BOOK
                    elif "Amaliy" in tt or "Laboratoriya" in tt:
                        badge_color = ft.Colors.PURPLE_700
                        icon = ft.Icons.LAPTOP_MAC
                    else:
                        badge_color = ft.Colors.ORANGE_700
                        icon = ft.Icons.SCHOOL
                        
                    schedule_content.append(ft.Card(
                        margin=ft.margin.symmetric(vertical=6), 
                        elevation=5, 
                        width=350, 
                        content=ft.Container(
                            padding=15, 
                            bgcolor="white", 
                            border_radius=ft.border_radius.all(12),
                            content=ft.Column([
                                ft.Row([
                                    ft.Text(f"{p['name']}-juftlik", weight="bold", color=ft.Colors.BLUE_GREY_700),
                                    ft.Container(
                                        content=ft.Row([ft.Icon(icon, size=14, color="white"), ft.Text(tt, color="white", size=12, weight="bold")], spacing=5),
                                        padding=ft.padding.symmetric(horizontal=12, vertical=6), 
                                        bgcolor=badge_color, 
                                        border_radius=20
                                    )
                                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                                ft.Text(s, size=18, weight="bold", color=ft.Colors.BLUE_900),
                                ft.Text(f"{p['start_time']} – {p['end_time']}", color=ft.Colors.GREY_700),
                                ft.Divider(height=5),
                                ft.Row([
                                    ft.Icon(ft.Icons.PERSON_OUTLINE, size=18, color=ft.Colors.GREY_600),
                                    ft.Text(t, color=ft.Colors.GREY_700, overflow=ft.TextOverflow.ELLIPSIS)
                                ], spacing=5),
                                ft.Row([
                                    ft.Icon(ft.Icons.ROOM_OUTLINED, size=18, color=ft.Colors.GREY_600), 
                                    ft.Text(r, color=ft.Colors.GREY_700)
                                ], spacing=5),
                            ], spacing=8))
                    ))
            
            schedule_content.append(ft.Container(height=40))

        column_control.controls = schedule_content
        column_control.update()

    # --- LOGIN FORMA ELEMENTLARI ---
    login_field = ft.TextField(
        label="Login (ID)", 
        keyboard_type=ft.KeyboardType.NUMBER, 
        width=350, 
        value="305211101436",
        filled=True,
        border_radius=10,
    )
    pwd_field = ft.TextField(
        label="Parol", 
        password=True, 
        can_reveal_password=True, 
        width=350, 
        filled=True,
        border_radius=10,
    )
    
    login_btn_content = ft.Row([
        ft.Icon(ft.Icons.LOGIN, color="white"),
        ft.Text("Kirish", size=20, weight="bold", color="white")
    ], spacing=10, alignment=ft.MainAxisAlignment.CENTER)
    
    login_btn = ft.ElevatedButton(
        content=login_btn_content,
        width=350, 
        height=58,
        bgcolor=ft.Colors.BLUE_700, 
        on_click=login,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=15), elevation=5)
    )
    
    login_container = ft.Column([
        ft.Container(height=100),
        ft.Image(src="https://student.bstu.uz/assets/images/logo.png", width=140),
        ft.Text("BSTU Talaba", size=36, weight="bold", color=ft.Colors.BLUE_800),
        ft.Text("Shaxsiy kabinetga kirish", color=ft.Colors.GREY_700, size=16),
        ft.Container(height=50),
        ft.Card(
            elevation=10, 
            margin=ft.margin.symmetric(horizontal=20),
            content=ft.Container(
                padding=25,
                content=ft.Column([
                    login_field,
                    pwd_field,
                    ft.Container(height=20),
                    login_btn,
                ], horizontal_alignment="center", spacing=15)
            )
        )
    ], horizontal_alignment="center", spacing=15)

    page.add(login_container)

ft.app(target=main)