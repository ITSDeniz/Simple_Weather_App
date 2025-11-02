import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import requests
import threading
from io import BytesIO
from PIL import Image
from customtkinter import CTkImage
import tkintermapview
import os
import json

# ---------- Data Layer ----------
class OpenMeteoClient:
    """
    Client for fetching weather data from Open-Meteo (no API key required), with unit support and sunrise/sunset.
    """
    GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    def get_coordinates(self, city: str) -> tuple:
        params = {"name": city, "count": 1}
        resp = requests.get(self.GEOCODE_URL, params=params)
        resp.raise_for_status()
        data = resp.json().get("results", [])
        if not data:
            raise ValueError(f"City '{city}' not found")
        loc = data[0]
        return loc["latitude"], loc["longitude"]

    def search_city_prefix(self, prefix: str, count: int = 5) -> list:
        params = {"name": prefix, "count": count}
        resp = requests.get(self.GEOCODE_URL, params=params)
        resp.raise_for_status()
        data = resp.json().get("results", [])
        suggestions = []
        for loc in data:
            name = loc.get("name")
            country = loc.get("country")
            admin = loc.get("admin1") or loc.get("admin2")
            display = f"{name}, {admin}, {country}" if admin else f"{name}, {country}"
            suggestions.append(display)
        return suggestions

    def fetch_weather(self, city: str, days: int = 5, unit: str = "celsius") -> dict:
        lat, lon = self.get_coordinates(city)
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": "true",
            "hourly": "temperature_2m,weathercode",
            "daily": "sunrise,sunset,temperature_2m_max,temperature_2m_min,weathercode",
            "timezone": "auto",
            "forecast_days": days,
            "temperature_unit": unit
        }
        resp = requests.get(self.FORECAST_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
        data["latitude"] = lat
        data["longitude"] = lon
        return data

# ---------- Model Layer ----------
class WeatherData:
    _CODE_MAP = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow fall", 73: "Moderate snow fall", 75: "Heavy snow fall",
        80: "Rain showers", 95: "Thunderstorm", 99: "Thunderstorm with hail"
    }

    def __init__(self, raw: dict):
        self._raw = raw

    @property
    def temperature(self) -> float:
        return self._raw["current_weather"]["temperature"]

    @property
    def description(self) -> str:
        code = self._raw["current_weather"]["weathercode"]
        return self._CODE_MAP.get(code, f"Code {code}")

    @property
    def sunrise(self) -> str:
        return self._raw.get("daily", {}).get("sunrise", [None])[0]

    @property
    def sunset(self) -> str:
        return self._raw.get("daily", {}).get("sunset", [None])[0]

    @property
    def hourly(self) -> list:
        times = self._raw.get("hourly", {}).get("time", [])
        temps = self._raw.get("hourly", {}).get("temperature_2m", [])
        codes = self._raw.get("hourly", {}).get("weathercode", [])
        return list(zip(times, temps, codes))

    @property
    def latitude(self) -> float:
        return self._raw.get("latitude")

    @property
    def longitude(self) -> float:
        return self._raw.get("longitude")

# ---------- GUI Layer ----------
class WeatherApp(ctk.CTk):
    ICON_DIR = os.path.join(os.path.dirname(__file__), "icons")
    FAV_FILE = os.path.join(os.path.dirname(__file__), "favorites.json")

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Weather Dashboard")
        self.geometry("650x1000")
        self.client = OpenMeteoClient()
        self.unit = "celsius"
        self.favorites = []
        self._load_favorites()
        self.current_suggestions = [] 

        self.sunrise_icon = self._load_icon_file("sunrise.png")
        self.sunset_icon = self._load_icon_file("sunset.png")
        self._build_ui()


    def _load_icon_file(self, filename: str) -> CTkImage:
        path = os.path.join(self.ICON_DIR, filename)
        if os.path.exists(path):
            pil_img = Image.open(path).resize((24,24))
            return CTkImage(light_image=pil_img, dark_image=pil_img, size=(24,24))
        return None

    def _load_favorites(self):
        try:
            with open(self.FAV_FILE, 'r', encoding='utf-8') as f:
                self.favorites = json.load(f)
        except Exception:
            self.favorites = []

    def _save_favorites(self):
        try:
            with open(self.FAV_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.favorites, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save favorites: {e}")

    def _build_ui(self):
        ctrl = ctk.CTkFrame(self)
        ctrl.pack(fill="x", pady=10, padx=10)

        self.city_var = tk.StringVar()
        entry = ctk.CTkEntry(ctrl, placeholder_text="Enter city…", textvariable=self.city_var)
        entry.pack(fill="x")
        entry.bind('<KeyRelease>', self._on_keyrelease)

        self.suggestion_frame = ctk.CTkScrollableFrame(
            ctrl, 
            height=100, 
            label_text="City Suggestions",
            fg_color="transparent" 
        )

        fav_btn = ctk.CTkButton(ctrl, text="⭐ Add Favorite", command=self._add_favorite)
        fav_btn.pack(pady=5)
        

        self.fav_list_frame = ctk.CTkScrollableFrame(
            ctrl, 
            height=100, 
            label_text="Favorites", 
            label_font=(None, 14, "bold")
        )
        self.fav_list_frame.pack(fill="x", pady=(5,10))
        

        self._rebuild_fav_list() 

        self.unit_toggle = ctk.CTkSegmentedButton(self, values=["C","F"], command=self._on_unit_change)
        self.unit_toggle.set("C"); self.unit_toggle.pack(pady=5)
        self.dark_switch = ctk.CTkSwitch(self, text="Dark Mode", command=self._on_dark_switch)
        self.dark_switch.select(); self.dark_switch.pack(pady=5)

        ctk.CTkButton(self, text="Get Weather", command=self._on_fetch).pack(pady=10)
        self.map_widget = tkintermapview.TkinterMapView(self, width=520, height=250, corner_radius=0)
        self.map_widget.pack(pady=10)

        self.temp_label = ctk.CTkLabel(self, text="Temp: --°", font=(None,24))
        self.temp_label.pack()
        self.desc_label = ctk.CTkLabel(self, text="Description: --", font=(None,16))
        self.desc_label.pack()

        self.sunrise_label = ctk.CTkLabel(
            self,
            text="Sunrise: --",
            image=self.sunrise_icon,
            compound="left",
            anchor="w",
            padx=5
        )
        self.sunrise_label.pack(fill="x", padx=10, pady=(10,2))

        self.sunset_label = ctk.CTkLabel(
            self,
            text="Sunset: --",
            image=self.sunset_icon,
            compound="left",
            anchor="w",
            padx=5
        )
        self.sunset_label.pack(fill="x", padx=10, pady=(2,10))

        self.hourly_frame = ctk.CTkScrollableFrame(self, height=300)
        self.hourly_frame.pack(fill="both", expand=True, padx=10, pady=10)

    def _rebuild_fav_list(self):
        for widget in self.fav_list_frame.winfo_children():
            widget.destroy()
        

        for city in self.favorites:
            btn = ctk.CTkButton(
                self.fav_list_frame, 
                text=city, 
                command=lambda c=city: self._on_fav_select(c),
                anchor="w",
                fg_color=("gray75", "gray25"),
                hover_color=("gray70", "gray35"),
                text_color=("black", "white")
            )
            btn.pack(fill="x", pady=2, padx=5)

    def _add_favorite(self):
        city = self.city_var.get().strip()
        if city and city not in self.favorites:
            self.favorites.append(city)
            self._save_favorites()
            self._rebuild_fav_list() 


    def _on_fav_select(self, city: str):
        self.city_var.set(city)
        self._on_fetch()

    def _on_keyrelease(self, event):
        text = self.city_var.get().strip()
        if hasattr(self, '_after_id'): self.after_cancel(self._after_id)
        if len(text) < 3:
            self.suggestion_frame.pack_forget(); return 
        self._after_id = self.after(300, lambda: threading.Thread(target=self._fetch_suggestions,args=(text,),daemon=True).start())

    def _fetch_suggestions(self, prefix):
        try: 
            sugg = self.client.search_city_prefix(prefix)
            self.current_suggestions = [s.split(',')[0] for s in sugg] 
        except: 
            sugg = []
            self.current_suggestions = [] 

        self.after(0, lambda: self._update_suggestions(sugg))

    def _update_suggestions(self, suggestions):
        for widget in self.suggestion_frame.winfo_children():
            widget.destroy()

        if suggestions:
            self.suggestion_frame.pack(fill="x", pady=(0,5))
            for i, s in enumerate(suggestions):
                city_name = s.split(',')[0]
                btn = ctk.CTkButton(
                    self.suggestion_frame, 
                    text=s, 
                    command=lambda name=city_name: self._on_select(name),
                    anchor="w",
                    fg_color=("gray85", "gray15"),
                    hover_color=("gray80", "gray25"),
                    text_color=("black", "white")
                )
                btn.pack(fill="x", pady=1, padx=5)
        else: 
            self.suggestion_frame.pack_forget()


    def _on_select(self, city_name: str):
        self.city_var.set(city_name)
        self.suggestion_frame.pack_forget()
        self._on_fetch() 


    def _on_unit_change(self, choice): 
        self.unit = 'fahrenheit' if choice=='F' else 'celsius'
        self._on_fetch() 

    def _on_dark_switch(self): ctk.set_appearance_mode('dark' if self.dark_switch.get() else 'light')

    def _on_fetch(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Input Error","Please enter a city name.")
            return
        threading.Thread(target=self._fetch_and_display,args=(city,),daemon=True).start()

    def _fetch_and_display(self, city):
        try:
            raw = self.client.fetch_weather(city,unit=self.unit)
            data = WeatherData(raw)
            self.after(0, lambda: self._update_ui(data))
        except Exception as e:
            self.after(0, lambda e=e: messagebox.showerror("Error",f"Could not fetch weather for {city}. Details: {str(e)}"))

    def _update_ui(self, data: WeatherData):
        self.map_widget.set_position(data.latitude,data.longitude)
        self.map_widget.set_zoom(10)
        sym = '°F' if self.unit=='fahrenheit' else '°C'
        self.temp_label.configure(text=f"Temp: {data.temperature}{sym}")
        self.desc_label.configure(text=data.description)
        if data.sunrise:
            self.sunrise_label.configure(text=f"Sunrise: {data.sunrise.split('T')[1]}")
        if data.sunset:
            self.sunset_label.configure(text=f"Sunset: {data.sunset.split('T')[1]}")
            
        for w in self.hourly_frame.winfo_children(): w.destroy()
        for time,temp,code in data.hourly[:24]:
            t = time.split('T')[1]

            lbl = ctk.CTkLabel(self.hourly_frame,text=f"{t}: {temp}{sym} ({WeatherData._CODE_MAP.get(code,'')})", font=(None, 12, "bold")) 
            lbl.pack(anchor="w",pady=2)

if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()