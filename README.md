# ☁️ CustomTkinter Weather Dashboard

A responsive and modern desktop weather application built with Python. This project demonstrates strong software architecture, asynchronous API handling, and the superior UI capabilities of the CustomTkinter library.

## 🖼️ Application Overview

This application provides real-time current weather data, a 24-hour forecast, and an interactive map view for any city around the world.

!(https://via.placeholder.com/600x800?text=Insert+Screenshot+Here)

---

## ✨ Features

This project showcases a range of technical skills, including:

* **Modern UI/UX:** Built using **CustomTkinter** for a cross-platform, modern aesthetic with support for **Dark Mode** and custom themes.
* **Layered Architecture (MVC):** Code is logically separated into **Data (API client)**, **Model (Data processing)**, and **GUI (View/Controller)** layers for maintainability.
* **Asynchronous Operations:** Uses Python **`threading`** to handle network calls (API fetching and geocoding) off the main thread, ensuring the GUI remains fast and responsive.
* **Dynamic UI Components:** Replaces standard `tkinter.Listbox` with custom-built, theme-consistent **`CTkScrollableFrame`** and **`CTkButton`** elements for city suggestions and favorites.
* **Persistent State:** Saves and loads a list of favorite cities using local **JSON file storage**.
* **API Integration:** Fetches and parses weather data from the open-source **Open-Meteo API**.
* **Interactive Mapping:** Integrates the **`tkintermapview`** widget to display the current location on a satellite or road map.

---

## 🛠️ Installation and Setup

### Prerequisites

You need Python 3.8 or higher installed on your system.

