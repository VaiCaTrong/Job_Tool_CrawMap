"""
Google Maps Crawler - Modern UI
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
import asyncio
import threading
from datetime import datetime
from fast_batch_crawler import (
    collect_all_urls_with_scroll, 
    crawl_place_by_url, 
    clean_text_for_sheets, 
    upload_to_sheets_async,
    get_all_cities,
    get_all_categories
)
from playwright.async_api import async_playwright
import json
import os

class ModernCrawlerUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Maps Crawler")
        self.root.geometry("1400x650")
        self.root.configure(bg='#f0f0f0')
        
        self.is_running = False
        self.playwright = None
        self.browser = None
        
        # Selected items
        self.selected_locations = []
        self.selected_categories = []
        
        # Hidden items (bi an, se bo qua khi crawl)
        self.hidden_locations = []
        self.hidden_categories = []
        
        # Crawl data
        self.current_crawl_data = []
        self.current_category = ""
        self.current_location = ""
        
        # Crawl state - ghi nho trang thai
        self.last_crawl_state = None  # Luu trang thai crawl cuoi cung
        
        # Style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Colors
        self.primary_color = '#2196F3'
        self.success_color = '#4CAF50'
        self.danger_color = '#f44336'
        self.bg_color = '#ffffff'
        
        self.create_widgets()
        self.center_window(self.root)
    
    def create_widgets(self):
        # Header
        header_frame = tk.Frame(self.root, bg=self.primary_color, height=60)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame, 
            text="🗺️ GOOGLE MAPS CRAWLER",
            font=("Segoe UI", 18, "bold"),
            bg=self.primary_color,
            fg="white"
        )
        title_label.pack(pady=15)
        
        # Main container - 2 cot
        main_container = tk.Frame(self.root, bg='#f0f0f0')
        main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # COT TRAI - Form input
        left_frame = tk.Frame(main_container, bg='#f0f0f0', width=600)
        left_frame.pack(side="left", fill="both", expand=False, padx=(0, 5))
        left_frame.pack_propagate(False)
        
        # COT PHAI - Log
        right_frame = tk.Frame(main_container, bg='#f0f0f0')
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))
        
        # Input section
        input_frame = tk.LabelFrame(
            left_frame,
            text="  Thông tin tìm kiếm  ",
            font=("Segoe UI", 11, "bold"),
            bg=self.bg_color,
            fg='#333',
            relief="flat",
            borderwidth=2
        )
        input_frame.pack(fill="x", pady=(0, 15))
        
        # Dia diem
        location_frame = tk.Frame(input_frame, bg=self.bg_color)
        location_frame.pack(fill="x", padx=15, pady=8)
        
        location_label = tk.Label(
            location_frame,
            text="📍 Địa điểm:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        location_label.pack(side="left")
        
        self.location_entry = tk.Entry(
            location_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1
        )
        self.location_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        # Placeholder text
        self.location_placeholder = "Nhập địa điểm (cách nhau bằng dấu phẩy)"
        self.location_entry.insert(0, self.location_placeholder)
        self.location_entry.config(fg='gray')
        
        def location_focus_in(event):
            if self.location_entry.get() == self.location_placeholder:
                self.location_entry.delete(0, tk.END)
                self.location_entry.config(fg='black')
        
        def location_focus_out(event):
            if not self.location_entry.get():
                self.location_entry.insert(0, self.location_placeholder)
                self.location_entry.config(fg='gray')
        
        def location_enter_pressed(event):
            """Xu ly khi bam Enter - them nhieu dia diem"""
            text = self.location_entry.get().strip()
            if text and text != self.location_placeholder:
                # Tach theo dau phay
                items = [item.strip() for item in text.split(',') if item.strip()]
                if items:
                    # Them vao danh sach selected
                    if not hasattr(self, 'selected_locations'):
                        self.selected_locations = []
                    
                    added = []
                    for item in items:
                        if item not in self.selected_locations:
                            self.selected_locations.append(item)
                            added.append(item)
                    
                    if added:
                        messagebox.showinfo(
                            "Thành công", 
                            f"Đã thêm {len(added)} địa điểm:\n" + "\n".join(f"• {item}" for item in added)
                        )
                        # Hien thi trong entry
                        self.location_entry.delete(0, tk.END)
                        self.location_entry.insert(0, ", ".join(self.selected_locations))
                        self.location_entry.config(fg='black')
        
        self.location_entry.bind('<FocusIn>', location_focus_in)
        self.location_entry.bind('<FocusOut>', location_focus_out)
        self.location_entry.bind('<Return>', location_enter_pressed)
        
        self.location_select_btn = tk.Button(
            location_frame,
            text="📋",
            font=("Segoe UI", 8, "bold"),
            bg='#2196F3',
            fg="white",
            activebackground='#1976D2',
            activeforeground="white",
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
            command=self.select_locations
        )
        self.location_select_btn.pack(side="left")
        
        # The loai
        category_frame = tk.Frame(input_frame, bg=self.bg_color)
        category_frame.pack(fill="x", padx=15, pady=8)
        
        category_label = tk.Label(
            category_frame,
            text="🏪 Thể loại:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        category_label.pack(side="left")
        
        self.category_entry = tk.Entry(
            category_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1
        )
        self.category_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        # Placeholder text
        self.category_placeholder = "Nhập thể loại (cách nhau bằng dấu phẩy)"
        self.category_entry.insert(0, self.category_placeholder)
        self.category_entry.config(fg='gray')
        
        def category_focus_in(event):
            if self.category_entry.get() == self.category_placeholder:
                self.category_entry.delete(0, tk.END)
                self.category_entry.config(fg='black')
        
        def category_focus_out(event):
            if not self.category_entry.get():
                self.category_entry.insert(0, self.category_placeholder)
                self.category_entry.config(fg='gray')
        
        def category_enter_pressed(event):
            """Xu ly khi bam Enter - them nhieu the loai"""
            text = self.category_entry.get().strip()
            if text and text != self.category_placeholder:
                # Tach theo dau phay
                items = [item.strip() for item in text.split(',') if item.strip()]
                if items:
                    # Them vao danh sach selected
                    if not hasattr(self, 'selected_categories'):
                        self.selected_categories = []
                    
                    added = []
                    for item in items:
                        if item not in self.selected_categories:
                            self.selected_categories.append(item)
                            added.append(item)
                    
                    if added:
                        messagebox.showinfo(
                            "Thành công", 
                            f"Đã thêm {len(added)} thể loại:\n" + "\n".join(f"• {item}" for item in added)
                        )
                        # Hien thi trong entry
                        self.category_entry.delete(0, tk.END)
                        self.category_entry.insert(0, ", ".join(self.selected_categories))
                        self.category_entry.config(fg='black')
        
        self.category_entry.bind('<FocusIn>', category_focus_in)
        self.category_entry.bind('<FocusOut>', category_focus_out)
        self.category_entry.bind('<Return>', category_enter_pressed)
        
        self.category_select_btn = tk.Button(
            category_frame,
            text="📋",
            font=("Segoe UI", 8, "bold"),
            bg='#2196F3',
            fg="white",
            activebackground='#1976D2',
            activeforeground="white",
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
            command=self.select_categories
        )
        self.category_select_btn.pack(side="left")
        
        # Rating filter
        rating_frame = tk.Frame(input_frame, bg=self.bg_color)
        rating_frame.pack(fill="x", padx=15, pady=8)
        
        rating_label = tk.Label(
            rating_frame,
            text="⭐ Rating:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        rating_label.pack(side="left")
        
        # From rating
        tk.Label(
            rating_frame,
            text="Từ:",
            font=("Segoe UI", 8),
            bg=self.bg_color,
            fg='#666'
        ).pack(side="left", padx=(0, 3))
        
        self.rating_from = tk.Entry(
            rating_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1,
            width=6
        )
        self.rating_from.pack(side="left", padx=(0, 8))
        
        # To rating
        tk.Label(
            rating_frame,
            text="Đến:",
            font=("Segoe UI", 8),
            bg=self.bg_color,
            fg='#666'
        ).pack(side="left", padx=(0, 3))
        
        self.rating_to = tk.Entry(
            rating_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1,
            width=6
        )
        self.rating_to.pack(side="left")
        
        # So luong
        limit_frame = tk.Frame(input_frame, bg=self.bg_color)
        limit_frame.pack(fill="x", padx=15, pady=8)
        
        limit_label = tk.Label(
            limit_frame,
            text="🔢 Số lượng:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        limit_label.pack(side="left")
        
        self.limit_entry = tk.Entry(
            limit_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1
        )
        self.limit_entry.pack(side="left", fill="x", expand=True)
        
        # Google Sheet URL
        sheet_url_frame = tk.Frame(input_frame, bg=self.bg_color)
        sheet_url_frame.pack(fill="x", padx=15, pady=8)
        
        sheet_url_label = tk.Label(
            sheet_url_frame,
            text="📊 Sheet URL:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        sheet_url_label.pack(side="left")
        
        self.sheet_url_entry = tk.Entry(
            sheet_url_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1
        )
        self.sheet_url_entry.pack(side="left", fill="x", expand=True)
        
        # Worksheet name
        worksheet_frame = tk.Frame(input_frame, bg=self.bg_color)
        worksheet_frame.pack(fill="x", padx=15, pady=8)
        
        worksheet_label = tk.Label(
            worksheet_frame,
            text="📝 Tên bảng:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color,
            fg='#333',
            width=10,
            anchor="w"
        )
        worksheet_label.pack(side="left")
        
        self.worksheet_name_entry = tk.Entry(
            worksheet_frame,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1
        )
        self.worksheet_name_entry.pack(side="left", fill="x", expand=True)
        self.worksheet_name_entry.insert(0, "crawldatamap_2")
        
        # Load sheet URL da luu
        self.load_sheet_config()
        
        # Test connection button
        test_btn_frame = tk.Frame(input_frame, bg=self.bg_color)
        test_btn_frame.pack(fill="x", padx=15, pady=(0, 8))
        
        tk.Label(test_btn_frame, text="", width=10, bg=self.bg_color).pack(side="left")
        
        self.test_sheet_btn = tk.Button(
            test_btn_frame,
            text="🔍 Kiểm tra kết nối",
            font=("Segoe UI", 8, "bold"),
            bg='#2196F3',
            fg="white",
            activebackground='#1976D2',
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self.test_sheet_connection
        )
        self.test_sheet_btn.pack(side="left")
        
        self.test_search_btn = tk.Button(
            test_btn_frame,
            text="🧪 Test tìm kiếm",
            font=("Segoe UI", 8, "bold"),
            bg='#FF5722',
            fg="white",
            activebackground='#E64A19',
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self.test_search_function
        )
        self.test_search_btn.pack(side="left", padx=(10, 0))
        
        # Progress section - BEN PHAI (LEN TREN)
        progress_frame = tk.LabelFrame(
            right_frame,
            text="  Tiến trình  ",
            font=("Segoe UI", 11, "bold"),
            bg=self.bg_color,
            fg='#333',
            relief="flat",
            borderwidth=2
        )
        progress_frame.pack(fill="x", pady=(0, 10))
        
        self.progress_label = tk.Label(
            progress_frame,
            text="Sẵn sàng...",
            font=("Segoe UI", 10),
            bg=self.bg_color,
            fg='#666'
        )
        self.progress_label.pack(pady=(5, 3))
        
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            mode='indeterminate',
            length=400
        )
        self.progress_bar.pack(pady=(0, 5), padx=20, fill="x")
        
        # Stats frame
        stats_frame = tk.Frame(progress_frame, bg=self.bg_color)
        stats_frame.pack(fill="x", padx=20, pady=(0, 5))
        
        self.stats_label = tk.Label(
            stats_frame,
            text="Đã crawl: 0 địa điểm | Thời gian: 0s",
            font=("Segoe UI", 9),
            bg=self.bg_color,
            fg='#666'
        )
        self.stats_label.pack()
        
        # Log section - BEN PHAI (DUOI TIEN TRINH)
        log_frame = tk.LabelFrame(
            right_frame,
            text="  Log  ",
            font=("Segoe UI", 11, "bold"),
            bg=self.bg_color,
            fg='#333',
            relief="flat",
            borderwidth=2
        )
        log_frame.pack(fill="both", expand=True)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=30,
            font=("Consolas", 9),
            bg='#1e1e1e',
            fg='#d4d4d4',
            insertbackground='white',
            relief="flat"
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Buttons - BEN TRAI (DUOI CUNG)
        button_frame = tk.Frame(left_frame, bg='#f0f0f0')
        button_frame.pack(side="bottom", fill="x", pady=(10, 0))
        
        # Row 1 buttons
        btn_row1 = tk.Frame(button_frame, bg='#f0f0f0')
        btn_row1.pack(fill="x", pady=(0, 5))
        
        self.start_button = tk.Button(
            btn_row1,
            text="▶ BẮT ĐẦU",
            font=("Segoe UI", 10, "bold"),
            bg=self.success_color,
            fg="white",
            activebackground='#45a049',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            command=self.start_crawl
        )
        self.start_button.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.stop_button = tk.Button(
            btn_row1,
            text="⏹ DỪNG",
            font=("Segoe UI", 10, "bold"),
            bg=self.danger_color,
            fg="white",
            activebackground='#da190b',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            state="disabled",
            command=self.stop_crawl
        )
        self.stop_button.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Row 2 buttons
        btn_row2 = tk.Frame(button_frame, bg='#f0f0f0')
        btn_row2.pack(fill="x", pady=(0, 5))
        
        self.history_button = tk.Button(
            btn_row2,
            text="📜 LỊCH SỬ",
            font=("Segoe UI", 9, "bold"),
            bg='#9C27B0',
            fg="white",
            activebackground='#7B1FA2',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=self.show_history
        )
        self.history_button.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.push_button = tk.Button(
            btn_row2,
            text="☁️ PUSH",
            font=("Segoe UI", 9, "bold"),
            bg='#FF5722',
            fg="white",
            activebackground='#E64A19',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=self.push_temp_data
        )
        self.push_button.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Row 3 button
        btn_row3 = tk.Frame(button_frame, bg='#f0f0f0')
        btn_row3.pack(fill="x")
        
        self.suggestions_button = tk.Button(
            btn_row3,
            text="💡 GỢI Ý",
            font=("Segoe UI", 9, "bold"),
            bg='#FF9800',
            fg="white",
            activebackground='#F57C00',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=self.show_suggestions
        )
        self.suggestions_button.pack(fill="x")
    
    def disable_inputs(self):
        """Vo hieu hoa tat ca cac o nhap lieu khi bat dau crawl"""
        self.location_entry.config(state='disabled')
        self.location_select_btn.config(state='disabled')
        self.category_entry.config(state='disabled')
        self.category_select_btn.config(state='disabled')
        self.rating_from.config(state='disabled')
        self.rating_to.config(state='disabled')
        self.limit_entry.config(state='disabled')
        self.sheet_url_entry.config(state='disabled')
        self.worksheet_name_entry.config(state='disabled')
        self.test_sheet_btn.config(state='disabled')
        self.push_button.config(state='disabled')  # Disable nut Push khi crawl
    
    def enable_inputs(self):
        """Kich hoat lai tat ca cac o nhap lieu khi ket thuc crawl"""
        self.location_entry.config(state='normal')
        self.location_select_btn.config(state='normal')
        self.category_entry.config(state='normal')
        self.category_select_btn.config(state='normal')
        self.rating_from.config(state='normal')
        self.rating_to.config(state='normal')
        self.limit_entry.config(state='normal')
        self.sheet_url_entry.config(state='normal')
        self.worksheet_name_entry.config(state='normal')
        self.test_sheet_btn.config(state='normal')
        self.push_button.config(state='normal')  # Enable nut Push khi ket thuc crawl
    
    def center_window(self, window):
        """Canh giua cua so"""
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f'{width}x{height}+{x}+{y}')
    
    def select_locations(self):
        """Chon nhieu dia diem"""
        select_window = tk.Toplevel(self.root)
        select_window.title("Chọn địa điểm")
        select_window.geometry("600x550")  # Tăng chiều cao để chứa dropdown
        select_window.configure(bg='#f0f0f0')
        self.center_window(select_window)
        
        # Header
        header = tk.Label(
            select_window,
            text="📍 CHỌN ĐỊA ĐIỂM",
            font=("Segoe UI", 14, "bold"),
            bg=self.primary_color,
            fg="white",
            pady=12
        )
        header.pack(fill="x")
        
        # Country selector
        country_frame = tk.Frame(select_window, bg='#f0f0f0')
        country_frame.pack(fill="x", padx=20, pady=(10, 5))
        
        country_label = tk.Label(
            country_frame,
            text="🌍 Quốc gia:",
            font=("Segoe UI", 10, "bold"),
            bg='#f0f0f0'
        )
        country_label.pack(side="left", padx=(0, 10))
        
        # Get list of countries
        from fast_batch_crawler import get_all_countries, get_all_cities
        countries = get_all_countries()
        
        # Default country
        if not hasattr(self, 'selected_country'):
            self.selected_country = countries[0] if countries else "Vietnam"
        
        country_var = tk.StringVar(value=self.selected_country)
        country_dropdown = ttk.Combobox(
            country_frame,
            textvariable=country_var,
            values=countries,
            state="readonly",
            font=("Segoe UI", 10),
            width=20
        )
        country_dropdown.pack(side="left")
        
        # Search
        search_frame = tk.Frame(select_window, bg='#f0f0f0')
        search_frame.pack(fill="x", padx=20, pady=(5, 10))
        
        search_entry = tk.Entry(
            search_frame,
            font=("Segoe UI", 10),
            relief="solid",
            borderwidth=1
        )
        search_entry.pack(fill="x")
        search_entry.insert(0, "🔍 Tìm kiếm...")
        
        # Listbox with scrollbar
        list_frame = tk.Frame(select_window, bg='#f0f0f0')
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        listbox = tk.Listbox(
            list_frame,
            font=("Segoe UI", 10),
            selectmode=tk.MULTIPLE,
            yscrollcommand=scrollbar.set,
            relief="solid",
            borderwidth=1
        )
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=listbox.yview)
        
        # Load locations based on selected country
        cities_list = []
        
        def load_locations_for_country(country):
            """Load locations for selected country"""
            nonlocal cities_list
            cities_list = get_all_cities(country)
            refresh_listbox()
        
        # Hien thi voi mau sac khac nhau
        def refresh_listbox():
            listbox.delete(0, tk.END)
            for city in cities_list:
                if city in self.hidden_locations:
                    listbox.insert(tk.END, f"🚫 {city}")
                    listbox.itemconfig(tk.END, fg='#999')
                else:
                    listbox.insert(tk.END, city)
            
            # Pre-select
            for i, city in enumerate(cities_list):
                if city in self.selected_locations:
                    listbox.selection_set(i)
        
        # Load initial locations
        load_locations_for_country(self.selected_country)
        
        # Country change handler
        def on_country_change(*args):
            selected_country = country_var.get()
            self.selected_country = selected_country
            load_locations_for_country(selected_country)
            search_entry.delete(0, tk.END)
            search_entry.insert(0, "🔍 Tìm kiếm...")
        
        country_dropdown.bind('<<ComboboxSelected>>', on_country_change)
        
        # Search function
        def search_filter(*args):
            search_text = search_entry.get().lower()
            if search_text == "🔍 tìm kiếm...":
                return
            
            listbox.delete(0, tk.END)
            for city in cities_list:
                if search_text in city.lower():
                    if city in self.hidden_locations:
                        listbox.insert(tk.END, f"🚫 {city}")
                        listbox.itemconfig(tk.END, fg='#999')
                    else:
                        listbox.insert(tk.END, city)
        
        search_entry.bind('<KeyRelease>', search_filter)
        search_entry.bind('<FocusIn>', lambda e: search_entry.delete(0, tk.END) if search_entry.get() == "🔍 Tìm kiếm..." else None)
        
        # Buttons
        btn_frame = tk.Frame(select_window, bg='#f0f0f0')
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        def select_all():
            listbox.selection_set(0, tk.END)
        
        def clear_all():
            listbox.selection_clear(0, tk.END)
        
        def hide_selected():
            """An cac dia diem da chon"""
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn địa điểm cần ẩn!")
                select_window.lift()
                select_window.focus_force()
                return
            
            for i in selected_indices:
                city = cities_list[i]
                if city not in self.hidden_locations:
                    self.hidden_locations.append(city)
            
            refresh_listbox()
            messagebox.showinfo("Thành công", f"Đã ẩn {len(selected_indices)} địa điểm!")
            select_window.lift()
            select_window.focus_force()
        
        def unhide_selected():
            """Hien lai cac dia diem da chon"""
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn địa điểm cần hiện!")
                select_window.lift()
                select_window.focus_force()
                return
            
            for i in selected_indices:
                city = cities_list[i]
                if city in self.hidden_locations:
                    self.hidden_locations.remove(city)
            
            refresh_listbox()
            messagebox.showinfo("Thành công", f"Đã hiện {len(selected_indices)} địa điểm!")
            select_window.lift()
            select_window.focus_force()
        
        def add_new():
            new_city = tk.simpledialog.askstring("Thêm địa điểm", "Nhập tên địa điểm mới:")
            if new_city and new_city.strip():
                new_city = new_city.strip()
                if new_city not in cities_list:
                    cities_list.append(new_city)
                    # Save to JSON
                    with open(locations_file, 'w', encoding='utf-8') as f:
                        json.dump(cities_list, f, ensure_ascii=False, indent=2)
                    # Refresh listbox
                    refresh_listbox()
                    # Select item vua them
                    listbox.selection_set(len(cities_list)-1)
                    messagebox.showinfo("Thành công", f"Đã thêm: {new_city}")
                    select_window.lift()
                    select_window.focus_force()
                else:
                    messagebox.showwarning("Cảnh báo", "Địa điểm đã tồn tại!")
                    select_window.lift()
                    select_window.focus_force()
        
        def delete_selected():
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn địa điểm cần xóa!")
                select_window.lift()
                select_window.focus_force()
                return
            
            items_to_delete = [cities_list[i] for i in selected_indices]
            confirm_msg = f"Bạn có chắc muốn xóa {len(items_to_delete)} địa điểm?\n\n"
            if len(items_to_delete) <= 5:
                confirm_msg += "\n".join(items_to_delete)
            else:
                confirm_msg += "\n".join(items_to_delete[:5]) + f"\n... và {len(items_to_delete)-5} địa điểm khác"
            
            result = messagebox.askyesno("Xác nhận xóa", confirm_msg)
            select_window.lift()
            select_window.focus_force()
            
            if result:
                for item in items_to_delete:
                    if item in cities_list:
                        cities_list.remove(item)
                    # Xoa khoi hidden list neu co
                    if item in self.hidden_locations:
                        self.hidden_locations.remove(item)
                
                # Save to JSON
                with open(locations_file, 'w', encoding='utf-8') as f:
                    json.dump(cities_list, f, ensure_ascii=False, indent=2)
                
                # Refresh listbox
                refresh_listbox()
                
                messagebox.showinfo("Thành công", f"Đã xóa {len(items_to_delete)} địa điểm!")
                select_window.lift()
                select_window.focus_force()
        
        def confirm():
            selected_indices = listbox.curselection()
            self.selected_locations = [cities_list[i] for i in selected_indices]
            
            if self.selected_locations:
                self.location_entry.delete(0, tk.END)
                self.location_entry.insert(0, f"{len(self.selected_locations)} địa điểm đã chọn")
            else:
                self.location_entry.delete(0, tk.END)
                self.location_entry.insert(0, "")
            
            select_window.destroy()
        
        # Row 1 buttons
        btn_row1 = tk.Frame(btn_frame, bg='#f0f0f0')
        btn_row1.pack(fill="x", pady=(0, 5))
        
        tk.Button(
            btn_row1,
            text="✓ Tất cả",
            font=("Segoe UI", 7),
            bg='#4CAF50',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=select_all
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="✗ Bỏ chọn",
            font=("Segoe UI", 7),
            bg='#f44336',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=clear_all
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="👁️ Ẩn",
            font=("Segoe UI", 7),
            bg='#9E9E9E',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=hide_selected
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="👁️ Hiện",
            font=("Segoe UI", 7),
            bg='#607D8B',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=unhide_selected
        ).pack(side="left", padx=(0, 3))
        
        # Row 2 buttons
        btn_row2 = tk.Frame(btn_frame, bg='#f0f0f0')
        btn_row2.pack(fill="x")
        
        tk.Button(
            btn_row2,
            text="➕ Thêm",
            font=("Segoe UI", 7),
            bg='#FF9800',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=add_new
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row2,
            text="🗑️ Xóa",
            font=("Segoe UI", 7),
            bg='#9E9E9E',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=delete_selected
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row2,
            text="OK",
            font=("Segoe UI", 8, "bold"),
            bg='#2196F3',
            fg="white",
            relief="flat",
            padx=20,
            pady=5,
            cursor="hand2",
            command=confirm
        ).pack(side="right")
    
    
    def translate_keyword(self):
        """Hien thi cua so dich tu khoa sang nhieu ngon ngu"""
        
        # Tao cua so dich
        translate_window = tk.Toplevel(self.root)
        translate_window.title("🌐 Dịch từ khóa")
        translate_window.geometry("700x500")
        translate_window.configure(bg='#f0f0f0')
        self.center_window(translate_window)
        
        # Header
        header = tk.Label(
            translate_window,
            text="🌐 DỊCH TỪ KHÓA",
            font=("Segoe UI", 14, "bold"),
            bg='#4CAF50',
            fg="white",
            pady=12
        )
        header.pack(fill="x")
        
        # Main content
        content_frame = tk.Frame(translate_window, bg='#f0f0f0')
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Left side - Input
        left_frame = tk.Frame(content_frame, bg='#f0f0f0')
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        tk.Label(
            left_frame,
            text="📝 Tiếng Việt",
            font=("Segoe UI", 11, "bold"),
            bg='#f0f0f0',
            fg='#333'
        ).pack(anchor="w", pady=(0, 5))
        
        input_text = tk.Text(
            left_frame,
            font=("Segoe UI", 10),
            relief="solid",
            borderwidth=1,
            wrap="word",
            height=15
        )
        input_text.pack(fill="both", expand=True)
        
        # Lay tu khoa hien tai neu co
        current_keyword = self.category_entry.get().strip()
        if current_keyword:
            input_text.insert("1.0", current_keyword)
        
        # Right side - Translations
        right_frame = tk.Frame(content_frame, bg='#f0f0f0')
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        tk.Label(
            right_frame,
            text="🌍 Bản dịch",
            font=("Segoe UI", 11, "bold"),
            bg='#f0f0f0',
            fg='#333'
        ).pack(anchor="w", pady=(0, 5))
        
        # Translation results frame
        trans_frame = tk.Frame(right_frame, bg='white', relief="solid", borderwidth=1)
        trans_frame.pack(fill="both", expand=True)
        
        # English
        en_label = tk.Label(
            trans_frame,
            text="🇬🇧 English:",
            font=("Segoe UI", 9, "bold"),
            bg='white',
            fg='#333',
            anchor="w"
        )
        en_label.pack(fill="x", padx=10, pady=(10, 2))
        
        en_result = tk.Label(
            trans_frame,
            text="",
            font=("Segoe UI", 10),
            bg='#E3F2FD',
            fg='#1976D2',
            anchor="w",
            relief="flat",
            padx=10,
            pady=8,
            wraplength=280,
            justify="left"
        )
        en_result.pack(fill="x", padx=10, pady=(0, 10))
        
        # Khmer (Cambodia)
        km_label = tk.Label(
            trans_frame,
            text="🇰🇭 ភាសាខ្មែរ (Khmer):",
            font=("Segoe UI", 9, "bold"),
            bg='white',
            fg='#333',
            anchor="w"
        )
        km_label.pack(fill="x", padx=10, pady=(0, 2))
        
        km_result = tk.Label(
            trans_frame,
            text="",
            font=("Segoe UI", 10),
            bg='#FFF3E0',
            fg='#E65100',
            anchor="w",
            relief="flat",
            padx=10,
            pady=8,
            wraplength=280,
            justify="left"
        )
        km_result.pack(fill="x", padx=10, pady=(0, 10))
        
        # Thai
        th_label = tk.Label(
            trans_frame,
            text="🇹🇭 ภาษาไทย (Thai):",
            font=("Segoe UI", 9, "bold"),
            bg='white',
            fg='#333',
            anchor="w"
        )
        th_label.pack(fill="x", padx=10, pady=(0, 2))
        
        th_result = tk.Label(
            trans_frame,
            text="",
            font=("Segoe UI", 10),
            bg='#F3E5F5',
            fg='#6A1B9A',
            anchor="w",
            relief="flat",
            padx=10,
            pady=8,
            wraplength=280,
            justify="left"
        )
        th_result.pack(fill="x", padx=10, pady=(0, 10))
        
        # Function to translate
        def do_translate():
            """Thuc hien dich"""
            from fast_batch_crawler import translate_keyword as translate_func
            import json
            import os
            
            keyword = input_text.get("1.0", "end-1c").strip()
            
            if not keyword:
                messagebox.showwarning("Cảnh báo", "Vui lòng nhập từ khóa!", parent=translate_window)
                return
            
            # Doc file translations
            translations_file = os.path.join(os.path.dirname(__file__), 'data', 'keyword_translations.json')
            translations = {}
            
            try:
                with open(translations_file, 'r', encoding='utf-8') as f:
                    translations = json.load(f)
            except:
                pass
            
            # Dich sang 3 ngon ngu
            def get_translation(keyword, country):
                """Lay ban dich, neu khong co thi tim tuong tu"""
                if country not in translations:
                    return None
                
                country_trans = translations[country]
                
                # Tim chinh xac
                if keyword in country_trans:
                    return country_trans[keyword]
                
                # Tim tuong tu (case-insensitive, bo dau cach)
                keyword_lower = keyword.lower().strip()
                for key, value in country_trans.items():
                    if keyword_lower == key.lower().strip():
                        return value
                    # Tim trong key (partial match)
                    if keyword_lower in key.lower() or key.lower() in keyword_lower:
                        return value
                
                return None
            
            # Dich
            en_trans = get_translation(keyword, "Cambodia")  # English
            th_trans = get_translation(keyword, "Thailand")  # Thai
            
            # Hien thi ket qua
            en_result.config(text=en_trans if en_trans else "(Chưa có bản dịch)")
            km_result.config(text=en_trans if en_trans else "(Chưa có bản dịch)")  # Khmer dung chung English
            th_result.config(text=th_trans if th_trans else "(Chưa có bản dịch)")
        
        # Function to apply translation
        def apply_translation(lang_name, result_label):
            """Ap dung ban dich"""
            translation = result_label.cget("text")
            
            if not translation or translation == "(Không có bản dịch)":
                messagebox.showwarning("Cảnh báo", f"Chưa có bản dịch {lang_name}!", parent=translate_window)
                return
            
            self.category_entry.delete(0, tk.END)
            self.category_entry.insert(0, translation)
            translate_window.destroy()
            messagebox.showinfo("Thành công", f"Đã áp dụng bản dịch {lang_name}:\n'{translation}'")
        
        # Buttons frame
        btn_frame = tk.Frame(translate_window, bg='#f0f0f0')
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        # Translate button
        tk.Button(
            btn_frame,
            text="🔄 Dịch",
            font=("Segoe UI", 9, "bold"),
            bg='#2196F3',
            fg="white",
            activebackground='#1976D2',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            command=do_translate
        ).pack(side="left", padx=(0, 10))
        
        # Apply buttons
        tk.Button(
            btn_frame,
            text="✅ Dùng English",
            font=("Segoe UI", 9),
            bg='#4CAF50',
            fg="white",
            activebackground='#45a049',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=lambda: apply_translation("English", en_result)
        ).pack(side="left", padx=(0, 5))
        
        tk.Button(
            btn_frame,
            text="✅ Dùng Khmer",
            font=("Segoe UI", 9),
            bg='#FF9800',
            fg="white",
            activebackground='#F57C00',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=lambda: apply_translation("Khmer", km_result)
        ).pack(side="left", padx=(0, 5))
        
        tk.Button(
            btn_frame,
            text="✅ Dùng Thai",
            font=("Segoe UI", 9),
            bg='#9C27B0',
            fg="white",
            activebackground='#7B1FA2',
            activeforeground="white",
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=lambda: apply_translation("Thai", th_result)
        ).pack(side="left", padx=(0, 5))
        
        # Close button
        tk.Button(
            btn_frame,
            text="❌ Đóng",
            font=("Segoe UI", 9),
            bg='#999',
            fg="white",
            activebackground='#777',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            command=translate_window.destroy
        ).pack(side="right")
        
        # Tip
        tip_label = tk.Label(
            translate_window,
            text="💡 Tip: Nhập từ khóa tiếng Việt bên trái, click 'Dịch', sau đó chọn bản dịch phù hợp",
            font=("Segoe UI", 8, "italic"),
            bg='#f0f0f0',
            fg='#666',
            wraplength=650,
            justify="center"
        )
        tip_label.pack(padx=20, pady=(0, 10))
        
        # Auto translate if there's text
        if current_keyword:
            do_translate()
    
    def show_keyword_suggestions(self):
        """Hien thi goi y tu khoa theo quoc gia"""
        from fast_batch_crawler import get_search_suggestions, translate_keyword
        
        # Lay tu khoa hien tai
        keyword = self.category_entry.get().strip()
        
        if not keyword:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập thể loại trước!")
            return
        
        # Lay quoc gia hien tai
        country = getattr(self, 'selected_country', 'Vietnam')
        
        # Tao cua so goi y
        suggest_window = tk.Toplevel(self.root)
        suggest_window.title("💡 Gợi ý từ khóa")
        suggest_window.geometry("500x400")
        suggest_window.configure(bg='#f0f0f0')
        self.center_window(suggest_window)
        
        # Header
        header = tk.Label(
            suggest_window,
            text=f"💡 GỢI Ý TỪ KHÓA - {country}",
            font=("Segoe UI", 14, "bold"),
            bg='#FF9800',
            fg="white",
            pady=12
        )
        header.pack(fill="x")
        
        # Info
        info_frame = tk.Frame(suggest_window, bg='#f0f0f0')
        info_frame.pack(fill="x", padx=20, pady=10)
        
        info_text = tk.Label(
            info_frame,
            text=f"Từ khóa gốc: '{keyword}'",
            font=("Segoe UI", 10, "bold"),
            bg='#f0f0f0',
            fg='#333'
        )
        info_text.pack(anchor="w")
        
        # Dich tu khoa
        translated = translate_keyword(keyword, country)
        
        if translated != keyword:
            trans_text = tk.Label(
                info_frame,
                text=f"🌐 Bản dịch: '{translated}'",
                font=("Segoe UI", 10),
                bg='#f0f0f0',
                fg='#2196F3'
            )
            trans_text.pack(anchor="w", pady=(5, 0))
        
        # Goi y
        suggestions = get_search_suggestions(keyword, country)
        
        suggest_label = tk.Label(
            suggest_window,
            text="📝 Các gợi ý tìm kiếm:",
            font=("Segoe UI", 10, "bold"),
            bg='#f0f0f0',
            fg='#333'
        )
        suggest_label.pack(anchor="w", padx=20, pady=(10, 5))
        
        # Listbox
        list_frame = tk.Frame(suggest_window, bg='#f0f0f0')
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        listbox = tk.Listbox(
            list_frame,
            font=("Segoe UI", 10),
            yscrollcommand=scrollbar.set,
            relief="solid",
            borderwidth=1
        )
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=listbox.yview)
        
        # Them goi y vao listbox
        for suggestion in suggestions:
            listbox.insert(tk.END, suggestion)
        
        # Buttons
        btn_frame = tk.Frame(suggest_window, bg='#f0f0f0')
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        def use_selected():
            """Su dung goi y da chon"""
            selection = listbox.curselection()
            if selection:
                selected_keyword = listbox.get(selection[0])
                self.category_entry.delete(0, tk.END)
                self.category_entry.insert(0, selected_keyword)
                suggest_window.destroy()
                messagebox.showinfo("Thành công", f"Đã áp dụng: '{selected_keyword}'")
            else:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn một gợi ý!")
                suggest_window.lift()
                suggest_window.focus_force()
        
        tk.Button(
            btn_frame,
            text="✅ Sử dụng",
            font=("Segoe UI", 9, "bold"),
            bg=self.success_color,
            fg="white",
            activebackground='#45a049',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            command=use_selected
        ).pack(side="left", padx=(0, 10))
        
        tk.Button(
            btn_frame,
            text="❌ Đóng",
            font=("Segoe UI", 9),
            bg='#999',
            fg="white",
            activebackground='#777',
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            command=suggest_window.destroy
        ).pack(side="left")
        
        # Tip
        tip_label = tk.Label(
            suggest_window,
            text="💡 Tip: Khi crawl ngoài Việt Nam, nên dùng từ khóa tiếng Anh để có nhiều kết quả hơn",
            font=("Segoe UI", 8, "italic"),
            bg='#f0f0f0',
            fg='#666',
            wraplength=450,
            justify="left"
        )
        tip_label.pack(padx=20, pady=(0, 10))
    
    def select_categories(self):
        """Chon nhieu the loai"""
        select_window = tk.Toplevel(self.root)
        select_window.title("Chọn thể loại")
        select_window.geometry("600x500")
        select_window.configure(bg='#f0f0f0')
        self.center_window(select_window)
        
        # Header
        header = tk.Label(
            select_window,
            text="🏪 CHỌN THỂ LOẠI",
            font=("Segoe UI", 14, "bold"),
            bg=self.primary_color,
            fg="white",
            pady=12
        )
        header.pack(fill="x")
        
        # Search
        search_frame = tk.Frame(select_window, bg='#f0f0f0')
        search_frame.pack(fill="x", padx=20, pady=10)
        
        search_entry = tk.Entry(
            search_frame,
            font=("Segoe UI", 10),
            relief="solid",
            borderwidth=1
        )
        search_entry.pack(fill="x")
        search_entry.insert(0, "🔍 Tìm kiếm...")
        
        # Listbox with scrollbar
        list_frame = tk.Frame(select_window, bg='#f0f0f0')
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        listbox = tk.Listbox(
            list_frame,
            font=("Segoe UI", 10),
            selectmode=tk.MULTIPLE,
            yscrollcommand=scrollbar.set,
            relief="solid",
            borderwidth=1
        )
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=listbox.yview)
        
        # Load from JSON file
        categories_file = 'data/categories.json'
        try:
            with open(categories_file, 'r', encoding='utf-8') as f:
                categories_list = json.load(f)
        except:
            categories_list = get_all_categories()
        
        # Hien thi voi mau sac khac nhau
        def refresh_listbox():
            listbox.delete(0, tk.END)
            for cat in categories_list:
                if cat in self.hidden_categories:
                    listbox.insert(tk.END, f"🚫 {cat}")
                    listbox.itemconfig(tk.END, fg='#999')
                else:
                    listbox.insert(tk.END, cat)
        
        refresh_listbox()
        
        # Pre-select
        for i, cat in enumerate(categories_list):
            if cat in self.selected_categories:
                listbox.selection_set(i)
        
        # Search function
        def search_filter(*args):
            search_text = search_entry.get().lower()
            if search_text == "🔍 tìm kiếm...":
                return
            
            listbox.delete(0, tk.END)
            for cat in categories_list:
                if search_text in cat.lower():
                    if cat in self.hidden_categories:
                        listbox.insert(tk.END, f"🚫 {cat}")
                        listbox.itemconfig(tk.END, fg='#999')
                    else:
                        listbox.insert(tk.END, cat)
        
        search_entry.bind('<KeyRelease>', search_filter)
        search_entry.bind('<FocusIn>', lambda e: search_entry.delete(0, tk.END) if search_entry.get() == "🔍 Tìm kiếm..." else None)
        
        # Buttons
        btn_frame = tk.Frame(select_window, bg='#f0f0f0')
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        def select_all():
            listbox.selection_set(0, tk.END)
        
        def clear_all():
            listbox.selection_clear(0, tk.END)
        
        def hide_selected():
            """An cac the loai da chon"""
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn thể loại cần ẩn!")
                select_window.lift()
                select_window.focus_force()
                return
            
            for i in selected_indices:
                cat = categories_list[i]
                if cat not in self.hidden_categories:
                    self.hidden_categories.append(cat)
            
            refresh_listbox()
            messagebox.showinfo("Thành công", f"Đã ẩn {len(selected_indices)} thể loại!")
            select_window.lift()
            select_window.focus_force()
        
        def unhide_selected():
            """Hien lai cac the loai da chon"""
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn thể loại cần hiện!")
                select_window.lift()
                select_window.focus_force()
                return
            
            for i in selected_indices:
                cat = categories_list[i]
                if cat in self.hidden_categories:
                    self.hidden_categories.remove(cat)
            
            refresh_listbox()
            messagebox.showinfo("Thành công", f"Đã hiện {len(selected_indices)} thể loại!")
            select_window.lift()
            select_window.focus_force()
        
        def add_new():
            new_category = tk.simpledialog.askstring("Thêm thể loại", "Nhập tên thể loại mới:")
            if new_category and new_category.strip():
                new_category = new_category.strip()
                if new_category not in categories_list:
                    categories_list.append(new_category)
                    # Save to JSON
                    with open(categories_file, 'w', encoding='utf-8') as f:
                        json.dump(categories_list, f, ensure_ascii=False, indent=2)
                    # Refresh listbox
                    refresh_listbox()
                    # Select item vua them
                    listbox.selection_set(len(categories_list)-1)
                    messagebox.showinfo("Thành công", f"Đã thêm: {new_category}")
                    select_window.lift()
                    select_window.focus_force()
                else:
                    messagebox.showwarning("Cảnh báo", "Thể loại đã tồn tại!")
                    select_window.lift()
                    select_window.focus_force()
        
        def delete_selected():
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn thể loại cần xóa!")
                select_window.lift()
                select_window.focus_force()
                return
            
            items_to_delete = [categories_list[i] for i in selected_indices]
            confirm_msg = f"Bạn có chắc muốn xóa {len(items_to_delete)} thể loại?\n\n"
            if len(items_to_delete) <= 5:
                confirm_msg += "\n".join(items_to_delete)
            else:
                confirm_msg += "\n".join(items_to_delete[:5]) + f"\n... và {len(items_to_delete)-5} thể loại khác"
            
            result = messagebox.askyesno("Xác nhận xóa", confirm_msg)
            select_window.lift()
            select_window.focus_force()
            
            if result:
                for item in items_to_delete:
                    if item in categories_list:
                        categories_list.remove(item)
                    # Xoa khoi hidden list neu co
                    if item in self.hidden_categories:
                        self.hidden_categories.remove(item)
                
                # Save to JSON
                with open(categories_file, 'w', encoding='utf-8') as f:
                    json.dump(categories_list, f, ensure_ascii=False, indent=2)
                
                # Refresh listbox
                refresh_listbox()
                
                messagebox.showinfo("Thành công", f"Đã xóa {len(items_to_delete)} thể loại!")
                select_window.lift()
                select_window.focus_force()
        
        def confirm():
            selected_indices = listbox.curselection()
            self.selected_categories = [categories_list[i] for i in selected_indices]
            
            if self.selected_categories:
                self.category_entry.delete(0, tk.END)
                self.category_entry.insert(0, f"{len(self.selected_categories)} thể loại đã chọn")
            else:
                self.category_entry.delete(0, tk.END)
                self.category_entry.insert(0, "")
            
            select_window.destroy()
        
        # Row 1 buttons
        btn_row1 = tk.Frame(btn_frame, bg='#f0f0f0')
        btn_row1.pack(fill="x", pady=(0, 5))
        
        tk.Button(
            btn_row1,
            text="✓ Tất cả",
            font=("Segoe UI", 7),
            bg='#4CAF50',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=select_all
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="✗ Bỏ chọn",
            font=("Segoe UI", 7),
            bg='#f44336',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=clear_all
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="👁️ Ẩn",
            font=("Segoe UI", 7),
            bg='#9E9E9E',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=hide_selected
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row1,
            text="👁️ Hiện",
            font=("Segoe UI", 7),
            bg='#607D8B',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=unhide_selected
        ).pack(side="left", padx=(0, 3))
        
        # Row 2 buttons
        btn_row2 = tk.Frame(btn_frame, bg='#f0f0f0')
        btn_row2.pack(fill="x")
        
        tk.Button(
            btn_row2,
            text="➕ Thêm",
            font=("Segoe UI", 7),
            bg='#FF9800',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=add_new
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row2,
            text="🗑️ Xóa",
            font=("Segoe UI", 7),
            bg='#9E9E9E',
            fg="white",
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=delete_selected
        ).pack(side="left", padx=(0, 3))
        
        tk.Button(
            btn_row2,
            text="OK",
            font=("Segoe UI", 8, "bold"),
            bg='#2196F3',
            fg="white",
            relief="flat",
            padx=20,
            pady=5,
            cursor="hand2",
            command=confirm
        ).pack(side="right")
    
    def log(self, message, color=None):
        """Ghi log voi mau"""
        self.log_text.insert(tk.END, f"{message}\n")
        if color:
            # Tag mau cho dong cuoi
            line_start = self.log_text.index("end-2c linestart")
            line_end = self.log_text.index("end-1c")
            tag_name = f"color_{color}"
            self.log_text.tag_add(tag_name, line_start, line_end)
            self.log_text.tag_config(tag_name, foreground=color)
        
        self.log_text.see(tk.END)
        self.root.update()
    
    def cleanup_paused_files(self):
        """Xoa tat ca file paused trong thu muc data"""
        try:
            data_dir = 'data'
            if os.path.exists(data_dir):
                for filename in os.listdir(data_dir):
                    if filename.startswith('paused_') and filename.endswith('.json'):
                        filepath = os.path.join(data_dir, filename)
                        try:
                            os.remove(filepath)
                            self.log(f"🗑️ Đã xóa file tạm: {filename}", '#9C27B0')
                        except Exception as e:
                            self.log(f"⚠ Không thể xóa file {filename}: {e}", '#FF9800')
        except Exception as e:
            self.log(f"⚠ Lỗi khi dọn dẹp file tạm: {e}", '#FF9800')
    
    def cleanup_temp_files(self):
        """Xoa tat ca file tam (temp_ va paused_) trong thu muc data"""
        try:
            data_dir = 'data'
            if os.path.exists(data_dir):
                count = 0
                for filename in os.listdir(data_dir):
                    if (filename.startswith('temp_') or filename.startswith('paused_')) and filename.endswith('.json'):
                        filepath = os.path.join(data_dir, filename)
                        try:
                            os.remove(filepath)
                            count += 1
                        except Exception as e:
                            self.log(f"⚠ Không thể xóa file {filename}: {e}", '#FF9800')
                
                if count > 0:
                    self.log(f"🗑️ Đã xóa {count} file tạm", '#9C27B0')
        except Exception as e:
            self.log(f"⚠ Lỗi khi dọn dẹp file tạm: {e}", '#FF9800')
    
    def load_sheet_config(self):
        """Load sheet config da luu"""
        try:
            config_file = 'data/sheet_config.json'
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    
                    sheet_url = config.get('sheet_url', '')
                    if sheet_url:
                        self.sheet_url_entry.delete(0, tk.END)
                        self.sheet_url_entry.insert(0, sheet_url)
                    
                    worksheet_name = config.get('worksheet_name', 'crawldatamap_2')
                    if worksheet_name:
                        self.worksheet_name_entry.delete(0, tk.END)
                        self.worksheet_name_entry.insert(0, worksheet_name)
        except:
            pass
    
    def save_sheet_config(self, sheet_url, worksheet_name):
        """Luu sheet config"""
        try:
            os.makedirs('data', exist_ok=True)
            config_file = 'data/sheet_config.json'
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'sheet_url': sheet_url,
                    'worksheet_name': worksheet_name
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Khong the luu sheet config: {e}")
    
    def test_sheet_connection(self):
        """Kiem tra ket noi Google Sheet va tao bang"""
        sheet_url = self.sheet_url_entry.get().strip()
        worksheet_name = self.worksheet_name_entry.get().strip()
        
        if not sheet_url:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập link Google Sheet!")
            return
        
        if not worksheet_name:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập tên bảng!")
            return
        
        # Kiem tra format URL
        if 'docs.google.com/spreadsheets' not in sheet_url:
            messagebox.showerror("Lỗi", "Link không hợp lệ!\nVui lòng nhập link Google Sheet đúng định dạng.")
            return
        
        # Bat dau spinner
        self.progress_bar.start(10)
        self.progress_label.config(text="Đang kiểm tra kết nối...")
        
        # Test connection trong thread rieng
        thread = threading.Thread(target=self.run_test_connection, args=(sheet_url, worksheet_name))
        thread.daemon = True
        thread.start()
    
    def run_test_connection(self, sheet_url, worksheet_name):
        """Chay test connection va tao bang"""
        try:
            from google_sheets_writer import GoogleSheetsWriter
            import os
            
            # Tim file credentials.json
            if os.path.exists("credentials.json"):
                cred_file = "credentials.json"
            else:
                # Dung spinner
                self.root.after(0, lambda: self.progress_bar.stop())
                self.root.after(0, lambda: self.progress_label.config(text="Sẵn sàng..."))
                
                self.root.after(0, lambda: messagebox.showwarning(
                    "Không tìm thấy credentials.json",
                    "File credentials.json không tồn tại!\n\n"
                    "Bạn có 2 lựa chọn:\n"
                    "1. Bỏ qua Google Sheets - Dữ liệu sẽ lưu file JSON\n"
                    "2. Setup Google Sheets - Xem: SETUP_GOOGLE_SHEETS.md\n\n"
                    "Bạn vẫn có thể crawl bình thường!"
                ))
                return
            
            sheets_writer = GoogleSheetsWriter(credentials_file=cred_file)
            
            # Kiem tra authenticate
            if not sheets_writer.authenticate():
                # Dung spinner
                self.root.after(0, lambda: self.progress_bar.stop())
                self.root.after(0, lambda: self.progress_label.config(text="Sẵn sàng..."))
                
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi xác thực",
                    "Không thể xác thực với Google Sheets!\n\n"
                    "Vui lòng kiểm tra:\n"
                    "1. File credentials.json có đúng định dạng\n"
                    "2. Service Account có quyền truy cập Sheet\n\n"
                    "Xem hướng dẫn: SETUP_GOOGLE_SHEETS.md"
                ))
                return
            
            # Kiem tra mo sheet va tao worksheet
            if not sheets_writer.create_or_open_sheet(sheet_url=sheet_url, worksheet_name=worksheet_name):
                # Dung spinner
                self.root.after(0, lambda: self.progress_bar.stop())
                self.root.after(0, lambda: self.progress_label.config(text="Sẵn sàng..."))
                
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi quyền truy cập",
                    "Không thể truy cập Google Sheet!\n\n"
                    "Vui lòng kiểm tra:\n"
                    "1. Link Google Sheet có đúng không\n"
                    "2. Đã share Sheet cho Service Account chưa\n\n"
                    "Cách share:\n"
                    "- Mở Google Sheet\n"
                    "- Bấm 'Share'\n"
                    "- Thêm email từ credentials.json\n"
                    "- Chọn quyền 'Editor'\n\n"
                    f"Email Service Account:\n{sheets_writer.service_account_email if hasattr(sheets_writer, 'service_account_email') else 'Xem trong credentials.json'}"
                ))
                return
            
            # Thanh cong - luu config
            self.save_sheet_config(sheet_url, worksheet_name)
            
            # Dung spinner
            self.root.after(0, lambda: self.progress_bar.stop())
            self.root.after(0, lambda: self.progress_label.config(text="Kết nối thành công!"))
            
            self.root.after(0, lambda: messagebox.showinfo(
                "Kết nối thành công!",
                f"✅ Đã kết nối thành công với Google Sheet!\n\n"
                f"📊 Sheet: {sheet_url[:50]}...\n"
                f"📝 Bảng: {worksheet_name}\n\n"
                f"Bạn có thể bắt đầu crawl dữ liệu."
            ))
            
            # Reset label sau 3 giay
            self.root.after(3000, lambda: self.progress_label.config(text="Sẵn sàng..."))
            
        except Exception as e:
            error_msg = str(e)
            
            # Dung spinner
            self.root.after(0, lambda: self.progress_bar.stop())
            self.root.after(0, lambda: self.progress_label.config(text="Lỗi kết nối!"))
            
            if 'credentials' in error_msg.lower():
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi credentials",
                    f"Lỗi với file credentials.json!\n\n"
                    f"Chi tiết: {error_msg}\n\n"
                    f"Vui lòng kiểm tra file credentials.json"
                ))
            elif 'permission' in error_msg.lower() or 'forbidden' in error_msg.lower():
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi quyền truy cập",
                    f"Không có quyền truy cập Google Sheet!\n\n"
                    f"Vui lòng share Sheet cho Service Account.\n\n"
                    f"Chi tiết: {error_msg}"
                ))
            else:
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi",
                    f"Có lỗi xảy ra:\n\n{error_msg}"
                ))
            
            # Reset label sau 3 giay
            self.root.after(3000, lambda: self.progress_label.config(text="Sẵn sàng..."))
    
    def push_temp_data(self):
        """Push tat ca file tam len Google Sheets - CHI DUNG KHI KHAN CAP"""
        # Tim tat ca file tam
        data_dir = 'data'
        temp_files = []
        
        if os.path.exists(data_dir):
            for filename in os.listdir(data_dir):
                if (filename.startswith('temp_') or filename.startswith('paused_') or filename.startswith('stopped_')) and filename.endswith('.json'):
                    temp_files.append(os.path.join(data_dir, filename))
        
        if not temp_files:
            messagebox.showinfo("Thông báo", "Không có file tạm nào để push!")
            return
        
        # Hien thi xac nhan
        result = messagebox.askyesno(
            "Xác nhận push dữ liệu",
            f"Tìm thấy {len(temp_files)} file tạm.\n\n"
            f"Bạn có muốn push tất cả dữ liệu lên Google Sheets?\n\n"
            f"Lưu ý: File tạm sẽ được xóa sau khi push thành công."
        )
        
        if not result:
            return
        
        # Chay push trong thread rieng
        thread = threading.Thread(target=self.run_push_thread, args=(temp_files,))
        thread.daemon = True
        thread.start()
    
    def run_push_thread(self, temp_files):
        """Chay push trong thread"""
        try:
            asyncio.run(self.push_async(temp_files))
        except Exception as e:
            self.log(f"\n❌ Lỗi khi push: {e}", '#f44336')
            messagebox.showerror("Lỗi", f"Không thể push dữ liệu:\n{e}")
    
    async def push_async(self, temp_files):
        """Push du lieu async"""
        self.log_text.delete(1.0, tk.END)
        self.log("="*70, '#FF5722')
        self.log("☁️ BẮT ĐẦU PUSH DỮ LIỆU TẠM LÊN GOOGLE SHEETS", '#FF5722')
        self.log("="*70, '#FF5722')
        self.log(f"📁 Tìm thấy {len(temp_files)} file tạm\n", '#2196F3')
        
        # Disable buttons
        self.push_button.config(state="disabled", bg='#cccccc')
        self.start_button.config(state="disabled", bg='#cccccc')
        self.progress_bar.start(10)
        
        all_data = []
        success_files = []
        
        try:
            # Doc tat ca file tam
            for i, filepath in enumerate(temp_files, 1):
                filename = os.path.basename(filepath)
                self.log(f"[{i}/{len(temp_files)}] Đọc file: {filename}", '#FFC107')
                
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        file_data = json.load(f)
                        
                    if 'data' in file_data:
                        data_list = file_data['data']
                        all_data.extend(data_list)
                        self.log(f"  ✓ Đọc được {len(data_list)} địa điểm", '#4CAF50')
                    else:
                        self.log(f"  ⚠ File không có dữ liệu", '#FF9800')
                        
                except Exception as e:
                    self.log(f"  ❌ Lỗi đọc file: {e}", '#f44336')
            
            if not all_data:
                self.log(f"\n⚠ Không có dữ liệu để push!", '#FF9800')
                messagebox.showwarning("Cảnh báo", "Không có dữ liệu trong các file tạm!")
                return
            
            # Upload len Google Sheets
            self.log(f"\n📊 Tổng cộng: {len(all_data)} địa điểm", '#2196F3')
            self.log(f"☁️ Đang upload lên Google Sheets...", '#FFC107')
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            sheet_name = f"push_{timestamp}"
            
            # Lay sheet URL va worksheet name tu input
            sheet_url = self.sheet_url_entry.get().strip() if hasattr(self, 'sheet_url_entry') else None
            worksheet_name = self.worksheet_name_entry.get().strip() if hasattr(self, 'worksheet_name_entry') else None
            
            success = await upload_to_sheets_async(
                all_data,
                sheet_name=sheet_name,
                query="mixed",
                location="mixed",
                category="mixed",
                sheet_url=sheet_url,
                worksheet_name=worksheet_name
            )
            
            if success:
                self.log(f"\n✅ PUSH THÀNH CÔNG!", '#4CAF50')
                self.log(f"✓ Đã lưu {len(all_data)} địa điểm vào Google Sheets", '#4CAF50')
                
                # Xoa tat ca file tam
                self.log(f"\n🗑️ Đang xóa file tạm...", '#9C27B0')
                deleted_count = 0
                for filepath in temp_files:
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                    except Exception as e:
                        self.log(f"  ⚠ Không thể xóa {os.path.basename(filepath)}: {e}", '#FF9800')
                
                self.log(f"✓ Đã xóa {deleted_count}/{len(temp_files)} file tạm", '#4CAF50')
                
                messagebox.showinfo(
                    "Push thành công!",
                    f"Đã push {len(all_data)} địa điểm lên Google Sheets!\n"
                    f"Đã xóa {deleted_count} file tạm."
                )
            else:
                self.log(f"\n❌ PUSH THẤT BẠI!", '#f44336')
                self.log(f"⚠ Không thể upload lên Google Sheets", '#FF9800')
                self.log(f"📁 Dữ liệu vẫn được giữ trong các file tạm", '#2196F3')
                
                messagebox.showerror(
                    "Push thất bại",
                    f"Không thể upload lên Google Sheets.\n"
                    f"Vui lòng kiểm tra:\n"
                    f"- Kết nối Internet\n"
                    f"- File credentials.json\n"
                    f"- Quyền truy cập Google Sheet"
                )
        
        except Exception as e:
            self.log(f"\n❌ Lỗi: {e}", '#f44336')
            messagebox.showerror("Lỗi", f"Có lỗi xảy ra:\n{e}")
        
        finally:
            # Enable buttons
            self.push_button.config(state="normal", bg='#FF5722')
            self.start_button.config(state="normal", bg=self.success_color)
            self.progress_bar.stop()
    
    def save_crawl_history(self, total_count, categories, locations, duration):
        """Luu lich su crawl thanh cong - chi giu 10 log moi nhat"""
        try:
            history_file = 'data/crawl_history.json'
            
            # Doc lich su cu
            history = []
            if os.path.exists(history_file):
                try:
                    with open(history_file, 'r', encoding='utf-8') as f:
                        history = json.load(f)
                except:
                    history = []
            
            # Tao danh sach ten
            if isinstance(categories, list) and len(categories) > 0:
                if len(categories) <= 3:
                    categories_text = ", ".join(categories)
                else:
                    categories_text = f"{', '.join(categories[:3])}... (+{len(categories)-3})"
            else:
                categories_text = "N/A"
            
            if isinstance(locations, list) and len(locations) > 0:
                if len(locations) <= 3:
                    locations_text = ", ".join(locations)
                else:
                    locations_text = f"{', '.join(locations[:3])}... (+{len(locations)-3})"
            else:
                locations_text = "N/A"
            
            # Tao log moi
            new_log = {
                'timestamp': datetime.now().isoformat(),
                'date': datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                'total_places': total_count,
                'categories_count': len(categories) if isinstance(categories, list) else 1,
                'categories_text': categories_text,
                'locations_count': len(locations) if isinstance(locations, list) else 1,
                'locations_text': locations_text,
                'duration': str(duration).split('.')[0],
                'status': 'success'
            }
            
            # Them vao dau danh sach (moi nhat len dau)
            history.insert(0, new_log)
            
            # Chi giu 10 log moi nhat
            history = history[:10]
            
            # Luu lai
            os.makedirs('data', exist_ok=True)
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
            
            self.log(f"📝 Đã lưu lịch sử crawl", '#9C27B0')
            
        except Exception as e:
            self.log(f"⚠ Không thể lưu lịch sử: {e}", '#FF9800')
    
    def show_history(self):
        """Hien thi lich su crawl"""
        history_window = tk.Toplevel(self.root)
        history_window.title("Lịch sử crawl")
        history_window.geometry("500x600")
        history_window.configure(bg='#f0f0f0')
        self.center_window(history_window)
        
        # Header
        header = tk.Label(
            history_window,
            text="📜 LỊCH SỬ CRAWL",
            font=("Segoe UI", 14, "bold"),
            bg='#9C27B0',
            fg="white",
            pady=12
        )
        header.pack(fill="x")
        
        # Content frame with scrollbar
        content_container = tk.Frame(history_window, bg='#f0f0f0')
        content_container.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Canvas and scrollbar
        canvas = tk.Canvas(content_container, bg='#f0f0f0', highlightthickness=0)
        scrollbar = tk.Scrollbar(content_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#f0f0f0')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # Bind canvas width to scrollable_frame width
        def configure_scrollable_frame(event):
            canvas.itemconfig(canvas_window, width=event.width)
        
        canvas.bind("<Configure>", configure_scrollable_frame)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Doc lich su
        history_file = 'data/crawl_history.json'
        history = []
        
        if os.path.exists(history_file):
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except:
                history = []
        
        if not history:
            # Khong co lich su
            no_history_label = tk.Label(
                scrollable_frame,
                text="Chưa có lịch sử crawl nào.\nHãy bắt đầu crawl để tạo lịch sử!",
                font=("Segoe UI", 11),
                bg='#f0f0f0',
                fg='#999',
                justify="center"
            )
            no_history_label.pack(expand=True, pady=50)
        else:
            # Hien thi lich su
            for i, log in enumerate(history, 1):
                # Container frame
                container = tk.Frame(scrollable_frame, bg='#f0f0f0')
                container.pack(fill="x", pady=(0, 8))
                
                # Header frame
                header_frame = tk.Frame(container, bg='#2196F3', relief="flat")
                header_frame.pack(fill="x")
                
                # STT ben trai
                tk.Label(
                    header_frame,
                    text=f"  #{i}",
                    font=("Segoe UI", 9, "bold"),
                    bg='#2196F3',
                    fg="white",
                    anchor="w"
                ).pack(side="left", padx=(5, 0), pady=6)
                
                # Thoi gian ben phai
                tk.Label(
                    header_frame,
                    text=f"{log.get('date', 'N/A')}  ",
                    font=("Segoe UI", 9),
                    bg='#2196F3',
                    fg="white",
                    anchor="e"
                ).pack(side="right", padx=(0, 5), pady=6)
                
                # Content frame
                content_frame = tk.Frame(container, bg=self.bg_color, relief="flat", borderwidth=1)
                content_frame.pack(fill="x")
                
                # Thong tin chi tiet - gon hon
                info_frame = tk.Frame(content_frame, bg=self.bg_color)
                info_frame.pack(fill="x", padx=10, pady=8)
                
                # Row 1
                row1 = tk.Frame(info_frame, bg=self.bg_color)
                row1.pack(fill="x", pady=2)
                tk.Label(row1, text="📊 Tổng:", font=("Segoe UI", 8, "bold"), bg=self.bg_color, fg='#666', width=8, anchor="w").pack(side="left")
                tk.Label(row1, text=f"{log.get('total_places', 0)} địa điểm", font=("Segoe UI", 8), bg=self.bg_color, fg='#4CAF50', anchor="w").pack(side="left")
                
                # Row 2 - The loai
                row2 = tk.Frame(info_frame, bg=self.bg_color)
                row2.pack(fill="x", pady=2)
                tk.Label(row2, text="🏪 Thể loại:", font=("Segoe UI", 8, "bold"), bg=self.bg_color, fg='#666', width=8, anchor="w").pack(side="left")
                categories_text = log.get('categories_text', f"{log.get('categories_count', 0)} thể loại")
                tk.Label(row2, text=categories_text, font=("Segoe UI", 8), bg=self.bg_color, fg='#333', anchor="w").pack(side="left", fill="x", expand=True)
                
                # Row 3 - Dia diem
                row3 = tk.Frame(info_frame, bg=self.bg_color)
                row3.pack(fill="x", pady=2)
                tk.Label(row3, text="📍 Địa điểm:", font=("Segoe UI", 8, "bold"), bg=self.bg_color, fg='#666', width=8, anchor="w").pack(side="left")
                locations_text = log.get('locations_text', f"{log.get('locations_count', 0)} địa điểm")
                tk.Label(row3, text=locations_text, font=("Segoe UI", 8), bg=self.bg_color, fg='#333', anchor="w").pack(side="left", fill="x", expand=True)
                
                # Row 4 - Thoi gian
                row4 = tk.Frame(info_frame, bg=self.bg_color)
                row4.pack(fill="x", pady=2)
                tk.Label(row4, text="⏱ Thời gian:", font=("Segoe UI", 8, "bold"), bg=self.bg_color, fg='#666', width=8, anchor="w").pack(side="left")
                tk.Label(row4, text=log.get('duration', 'N/A'), font=("Segoe UI", 8), bg=self.bg_color, fg='#333', anchor="w").pack(side="left")
        
        # Button frame
        btn_frame = tk.Frame(history_window, bg='#f0f0f0')
        btn_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        def clear_history():
            result = messagebox.askyesno(
                "Xác nhận xóa",
                "Bạn có chắc muốn xóa toàn bộ lịch sử crawl?",
                parent=history_window
            )
            if result:
                try:
                    if os.path.exists(history_file):
                        os.remove(history_file)
                    messagebox.showinfo("Thành công", "Đã xóa lịch sử!", parent=history_window)
                    history_window.destroy()
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Không thể xóa lịch sử: {e}", parent=history_window)
        
        def close_window():
            if history:
                canvas.unbind_all("<MouseWheel>")
            history_window.destroy()
        
        if history:
            tk.Button(
                btn_frame,
                text="🗑️ Xóa lịch sử",
                font=("Segoe UI", 9, "bold"),
                bg='#f44336',
                fg="white",
                relief="flat",
                padx=15,
                pady=6,
                cursor="hand2",
                command=clear_history
            ).pack(side="left")
        
        tk.Button(
            btn_frame,
            text="Đóng",
            font=("Segoe UI", 9, "bold"),
            bg='#2196F3',
            fg="white",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=close_window
        ).pack(side="right")
    
    def show_suggestions(self):
        """Hien thi goi y"""
        suggestions_window = tk.Toplevel(self.root)
        suggestions_window.title("Gợi ý tỉnh thành và thể loại")
        suggestions_window.geometry("800x600")
        suggestions_window.configure(bg='#f0f0f0')
        self.center_window(suggestions_window)
        
        # Header
        header = tk.Label(
            suggestions_window,
            text="💡 GỢI Ý TỈNH THÀNH VÀ THỂ LOẠI",
            font=("Segoe UI", 16, "bold"),
            bg=self.primary_color,
            fg="white",
            pady=15
        )
        header.pack(fill="x")
        
        # Content
        content_frame = tk.Frame(suggestions_window, bg='#f0f0f0')
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Cities
        cities_frame = tk.LabelFrame(
            content_frame,
            text="  Tỉnh thành (73)  ",
            font=("Segoe UI", 11, "bold"),
            bg=self.bg_color
        )
        cities_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        cities_text = scrolledtext.ScrolledText(
            cities_frame,
            height=10,
            font=("Segoe UI", 9),
            wrap=tk.WORD
        )
        cities_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        cities = get_all_cities()
        cities_text.insert(tk.END, ", ".join(cities))
        cities_text.config(state="disabled")
        
        # Categories
        categories_frame = tk.LabelFrame(
            content_frame,
            text="  Thể loại (47)  ",
            font=("Segoe UI", 11, "bold"),
            bg=self.bg_color
        )
        categories_frame.pack(fill="both", expand=True)
        
        categories_text = scrolledtext.ScrolledText(
            categories_frame,
            height=10,
            font=("Segoe UI", 9),
            wrap=tk.WORD
        )
        categories_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        categories = get_all_categories()
        categories_text.insert(tk.END, ", ".join(categories))
        categories_text.config(state="disabled")
    
    def start_crawl(self):
        """Bat dau crawl"""
        if self.is_running:
            return
        
        # Kiem tra da chon dia diem va the loai chua
        if self.selected_locations:
            locations = self.selected_locations
        else:
            location_text = self.location_entry.get().strip()
            # Kiem tra neu la placeholder thi bo qua
            if location_text and location_text != self.location_placeholder:
                # Tach theo dau phay
                locations = [loc.strip() for loc in location_text.split(',') if loc.strip()]
            else:
                locations = []
        
        if self.selected_categories:
            categories = self.selected_categories
        else:
            category_text = self.category_entry.get().strip()
            # Kiem tra neu la placeholder thi bo qua
            if category_text and category_text != self.category_placeholder:
                # Tach theo dau phay
                categories = [cat.strip() for cat in category_text.split(',') if cat.strip()]
            else:
                categories = []
        
        limit_text = self.limit_entry.get().strip()
        
        limit = None
        if limit_text:
            try:
                limit = int(limit_text)
                if limit <= 0:
                    messagebox.showwarning("Cảnh báo", "Số lượng phải lớn hơn 0!")
                    return
            except:
                messagebox.showwarning("Cảnh báo", "Số lượng không hợp lệ!")
                return
        
        # Kiem tra rating filter
        rating_filter = None
        rating_from_text = self.rating_from.get().strip()
        rating_to_text = self.rating_to.get().strip()
        
        # Neu nhap 1 trong 2 o thi phai nhap ca 2
        if rating_from_text or rating_to_text:
            if not rating_from_text or not rating_to_text:
                messagebox.showwarning("Cảnh báo", "Phải nhập cả 2 ô rating (Từ và Đến)!")
                return
            
            try:
                rating_from = float(rating_from_text)
                rating_to = float(rating_to_text)
                
                if rating_from < 0 or rating_from > 5 or rating_to < 0 or rating_to > 5:
                    messagebox.showwarning("Cảnh báo", "Rating phải từ 0 đến 5!")
                    return
                
                if rating_from > rating_to:
                    messagebox.showwarning("Cảnh báo", "Rating 'Từ' phải nhỏ hơn hoặc bằng 'Đến'!")
                    return
                
                rating_filter = (rating_from, rating_to)
            except:
                messagebox.showwarning("Cảnh báo", "Rating không hợp lệ!")
                return
        
        resume_crawl = False
        
        # Hien thi bang xac nhan
        confirm_msg = "XÁC NHẬN THÔNG TIN CRAWL\n\n"
        confirm_msg += f"📍 Địa điểm: "
        if locations:
            if len(locations) <= 5:
                confirm_msg += f"{', '.join(locations)}\n"
            else:
                confirm_msg += f"{len(locations)} địa điểm đã chọn\n"
        else:
            confirm_msg += "TẤT CẢ (73 tỉnh thành)\n"
        
        confirm_msg += f"\n🏪 Thể loại: "
        if categories:
            if len(categories) <= 5:
                confirm_msg += f"{', '.join(categories)}\n"
            else:
                confirm_msg += f"{len(categories)} thể loại đã chọn\n"
        else:
            confirm_msg += "TẤT CẢ (48 thể loại)\n"
        
        confirm_msg += f"\n🔢 Số lượng mỗi địa điểm: {limit if limit else 'Crawl hết'}\n"
        
        if rating_filter:
            confirm_msg += f"\n⭐ Lọc rating: {rating_filter[0]} - {rating_filter[1]} sao\n"
        else:
            confirm_msg += f"\n⭐ Lọc rating: Không (lấy hết)\n"
        
        # Tinh toan so lan crawl
        num_locations = len(locations) if locations else 73
        num_categories = len(categories) if categories else 48
        total_crawls = num_locations * num_categories
        
        confirm_msg += f"\n📊 Tổng số lần crawl: {total_crawls}\n"
        confirm_msg += f"\n⚠️ Quá trình này có thể mất nhiều thời gian!\n"
        confirm_msg += f"\nBạn có muốn bắt đầu không?"
        
        result = messagebox.askyesno("Xác nhận", confirm_msg)
        
        if not result:
            return
        
        self.is_running = True
        self.start_button.config(state="disabled", bg='#cccccc')
        self.stop_button.config(state="normal", bg=self.danger_color)
        self.progress_bar.start(10)
        
        # Vo hieu hoa tat ca cac o nhap lieu
        self.disable_inputs()
        
        if not resume_crawl:
            self.log_text.delete(1.0, tk.END)
            self.log("="*70, '#4CAF50')
            self.log(f"📍 Địa điểm: {len(locations) if locations else 'TẤT CẢ (73 tỉnh)'}", '#2196F3')
            if locations and len(locations) <= 5:
                self.log(f"   {', '.join(locations)}", '#2196F3')
            self.log(f"🏪 Thể loại: {len(categories) if categories else 'TẤT CẢ (47 thể loại)'}", '#2196F3')
            if categories and len(categories) <= 5:
                self.log(f"   {', '.join(categories)}", '#2196F3')
            self.log(f"🔢 Số lượng: {limit if limit else 'Crawl hết'}", '#2196F3')
            if rating_filter:
                self.log(f"⭐ Lọc rating: {rating_filter[0]} - {rating_filter[1]} sao", '#FF9800')
            self.log("="*70, '#4CAF50')
        
        # Chay trong thread rieng
        thread = threading.Thread(target=self.run_crawl_thread, args=(locations, categories, limit, rating_filter, resume_crawl))
        thread.daemon = True
        thread.start()
    
    def stop_crawl(self):
        """Dung crawl va luu vao sheet"""
        if not self.is_running:
            return
        
        self.is_running = False
        self.log("\n⏹ Đang dừng và lưu dữ liệu vào sheet...", '#f44336')
    
    def run_crawl_thread(self, locations, categories, limit, rating_filter, resume_crawl=False):
        """Chay crawl trong thread"""
        try:
            asyncio.run(self.crawl_async(locations, categories, limit, rating_filter, resume_crawl))
        except Exception as e:
            self.log(f"\n❌ Lỗi: {e}", '#f44336')
        finally:
            # Reset trang thai va nut
            self.is_running = False
            self.start_button.config(state="normal", bg=self.success_color, text="▶ BẮT ĐẦU CRAWL")
            self.stop_button.config(state="disabled", bg='#cccccc')
            self.progress_bar.stop()
            
            # Kich hoat lai tat ca cac o nhap lieu
            self.enable_inputs()
    
    async def crawl_async(self, locations, categories, limit, rating_filter, resume_crawl=False):
        """Crawl async"""
        start_time = datetime.now()
        
        # Neu khong chon dia diem, crawl tat ca tinh thanh
        if not locations:
            locations = get_all_cities()
            if not resume_crawl:
                self.log(f"\n📍 Sẽ crawl {len(locations)} tỉnh thành", '#FF9800')
        
        # Neu khong chon the loai, crawl tat ca the loai
        if not categories:
            categories = get_all_categories()
            if not resume_crawl:
                self.log(f"🏪 Sẽ crawl {len(categories)} thể loại", '#FF9800')
        
        # LOC BO cac dia diem va the loai bi an
        locations = [loc for loc in locations if loc not in self.hidden_locations]
        categories = [cat for cat in categories if cat not in self.hidden_categories]
        
        if not locations:
            self.log(f"\n⚠ Không có địa điểm nào để crawl (tất cả đã bị ẩn)", '#FF9800')
            messagebox.showwarning("Cảnh báo", "Không có địa điểm nào để crawl!\nTất cả địa điểm đã bị ẩn.")
            return
        
        if not categories:
            self.log(f"\n⚠ Không có thể loại nào để crawl (tất cả đã bị ẩn)", '#FF9800')
            messagebox.showwarning("Cảnh báo", "Không có thể loại nào để crawl!\nTất cả thể loại đã bị ẩn.")
            return
        
        if not resume_crawl:
            if self.hidden_locations:
                self.log(f"🚫 Đã ẩn {len(self.hidden_locations)} địa điểm", '#999')
            if self.hidden_categories:
                self.log(f"🚫 Đã ẩn {len(self.hidden_categories)} thể loại", '#999')
        
        self.playwright = await async_playwright().start()
        
        # Tao profile rieng cho crawler (khong xung dot voi Edge dang chay)
        import os
        
        # Tao thu muc profile rieng
        crawler_profile = os.path.join(os.getcwd(), 'edge_crawler_profile')
        os.makedirs(crawler_profile, exist_ok=True)
        
        self.log("🌐 Mở Edge với profile crawler...", '#FFC107')
        self.log("ℹ️  Lần đầu chạy cần đăng nhập Google Maps", '#FFC107')
        
        self.browser = await self.playwright.chromium.launch_persistent_context(
            crawler_profile,
            headless=False,
            channel="msedge",
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox'
            ],
            ignore_default_args=['--enable-automation'],
            viewport={'width': 1920, 'height': 1080}
        )
        
        page = self.browser.pages[0] if self.browser.pages else await self.browser.new_page()
        
        # Bien danh dau crawl hoan thanh thanh cong
        crawl_completed_successfully = False
        
        # Neu resume, lay du lieu cu
        if resume_crawl and self.last_crawl_state:
            total_results = self.last_crawl_state['total_results']
            start_cat_idx = self.last_crawl_state['cat_idx']
            start_loc_idx = self.last_crawl_state['loc_idx']
            self.current_crawl_data = total_results
        else:
            total_results = []
            self.current_crawl_data = []
            start_cat_idx = 0
            start_loc_idx = 0
        
        try:
            for cat_idx, cat in enumerate(categories, 1):
                if not self.is_running:
                    break
                
                # Bo qua cac category da crawl
                if resume_crawl and cat_idx < start_cat_idx:
                    continue
                
                self.current_category = cat
                
                self.log(f"\n{'='*70}", '#4CAF50')
                self.log(f"🏪 THỂ LOẠI [{cat_idx}/{len(categories)}]: {cat.upper()}", '#2196F3')
                self.log(f"{'='*70}", '#4CAF50')
                
                for loc_idx, loc in enumerate(locations, 1):
                    if not self.is_running:
                        break
                    
                    # Bo qua cac location da crawl (chi ap dung cho category hien tai)
                    if resume_crawl and cat_idx == start_cat_idx and loc_idx <= start_loc_idx:
                        self.log(f"\n📍 {loc} - {cat} (Đã crawl, bỏ qua)", '#999')
                        continue
                    
                    self.current_location = loc
                    self.progress_label.config(text=f"Đang crawl: {cat} - {loc} ({loc_idx}/{len(locations)})")
                    
                    results = await self.crawl_single_location(page, loc, cat, limit, rating_filter)
                    total_results.extend(results)
                    self.current_crawl_data = total_results
                    
                    # Luu trang thai hien tai
                    duration = datetime.now() - start_time
                    self.last_crawl_state = {
                        'total_results': total_results,
                        'cat_idx': cat_idx,
                        'loc_idx': loc_idx,
                        'current_category': cat,
                        'current_location': loc,
                        'crawled_count': len(total_results),
                        'elapsed_time': str(duration).split('.')[0],
                        'locations': locations,
                        'categories': categories,
                        'limit': limit,
                        'rating_filter': rating_filter
                    }
                    
                    # Update stats
                    self.stats_label.config(
                        text=f"Đã crawl: {len(total_results)} địa điểm | Thời gian: {duration}"
                    )
            
            # CHI upload khi hoan thanh (khong bi dung)
            crawl_completed_successfully = False
            if self.is_running:
                # Danh dau da hoan thanh thanh cong
                crawl_completed_successfully = True
                self.is_running = False
                
                end_time = datetime.now()
                duration = end_time - start_time
                
                self.log(f"\n{'='*70}", '#4CAF50')
                self.log(f"✅ HOÀN THÀNH!", '#4CAF50')
                self.log(f"{'='*70}", '#4CAF50')
                self.log(f"📊 Thể loại đã crawl: {len(categories)}")
                self.log(f"📍 Tỉnh thành đã crawl: {len(locations)}")
                self.log(f"🎯 Tổng số địa điểm: {len(total_results)}")
                self.log(f"⏱ Thời gian: {duration}")
                if duration.total_seconds() > 0 and len(total_results) > 0:
                    self.log(f"⚡ Tốc độ: {len(total_results)/duration.total_seconds():.2f} places/second")
                
                self.progress_label.config(text="Hoàn thành!")
                
                # Upload tat ca du lieu vao sheet
                if len(total_results) > 0:
                    self.log(f"\n☁️ Upload tất cả dữ liệu vào Google Sheets...", '#FFC107')
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    sheet_name = f"complete_{timestamp}"
                    
                    # Lay sheet URL va worksheet name tu input
                    sheet_url = self.sheet_url_entry.get().strip() if hasattr(self, 'sheet_url_entry') else None
                    worksheet_name = self.worksheet_name_entry.get().strip() if hasattr(self, 'worksheet_name_entry') else None
                    
                    success = await upload_to_sheets_async(
                        total_results,
                        sheet_name=sheet_name,
                        query="mixed",
                        location="mixed",
                        category="mixed",
                        sheet_url=sheet_url,
                        worksheet_name=worksheet_name
                    )
                    
                    if success:
                        self.log(f"✓ Đã lưu {len(total_results)} địa điểm vào Google Sheets", '#4CAF50')
                        
                        # Luu lich su crawl
                        self.save_crawl_history(len(total_results), categories, locations, duration)
                        
                        # Xoa tat ca file tam (temp_ va paused_)
                        self.cleanup_temp_files()
                        
                        messagebox.showinfo("Thành công", f"Đã crawl và lưu {len(total_results)} địa điểm vào Google Sheets!")
                    else:
                        self.log(f"⚠ Không thể lưu vào Google Sheets", '#FF9800')
                        messagebox.showwarning("Cảnh báo", f"Đã crawl {len(total_results)} địa điểm nhưng không thể upload lên Sheets.\nDữ liệu được lưu trong các file tạm.")
                else:
                    messagebox.showinfo("Hoàn thành", "Không có dữ liệu để lưu.")
                
                # Xoa trang thai sau khi hoan thanh
                self.last_crawl_state = None
            
        except Exception as e:
            self.log(f"\n❌ Lỗi: {e}", '#f44336')
        
        finally:
            # Neu bi dung GIUA CHUNG (khong phai hoan thanh), luu du lieu vao sheet
            if not crawl_completed_successfully and len(self.current_crawl_data) > 0:
                self.log(f"\n{'='*70}", '#FF9800')
                self.log(f"⏹ DỪNG - TỰ ĐỘNG LƯU DỮ LIỆU VÀO SHEET", '#FF9800')
                self.log(f"{'='*70}", '#FF9800')
                self.log(f"📊 Đã crawl được: {len(self.current_crawl_data)} địa điểm", '#FF9800')
                
                # Upload to Google Sheets
                self.log(f"☁️ Upload to Google Sheets...", '#FFC107')
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                sheet_name = f"stopped_{timestamp}"
                
                # Lay sheet URL va worksheet name tu input
                sheet_url = self.sheet_url_entry.get().strip() if hasattr(self, 'sheet_url_entry') else None
                worksheet_name = self.worksheet_name_entry.get().strip() if hasattr(self, 'worksheet_name_entry') else None
                
                # Upload tat ca du lieu
                success = await upload_to_sheets_async(
                    self.current_crawl_data,
                    sheet_name=sheet_name,
                    query="mixed",
                    location="mixed",
                    category="mixed",
                    sheet_url=sheet_url,
                    worksheet_name=worksheet_name
                )
                
                if success:
                    self.log(f"✓ Đã lưu {len(self.current_crawl_data)} địa điểm vào Google Sheets", '#4CAF50')
                    
                    # Luu lich su crawl
                    duration = datetime.now() - start_time
                    self.save_crawl_history(
                        len(self.current_crawl_data),
                        categories if 'categories' in locals() else [],
                        locations if 'locations' in locals() else [],
                        duration
                    )
                    
                    # Xoa tat ca file tam (temp_ va paused_)
                    self.cleanup_temp_files()
                    
                    messagebox.showinfo(
                        "Đã lưu dữ liệu", 
                        f"Đã tự động lưu {len(self.current_crawl_data)} địa điểm vào Google Sheets!"
                    )
                else:
                    self.log(f"⚠ Không thể lưu vào Google Sheets", '#FF9800')
                    
                    # Luu file backup neu upload that bai
                    os.makedirs('data', exist_ok=True)
                    filename = f"data/stopped_{timestamp}.json"
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump({
                            'crawl_info': {
                                'total_crawled': len(self.current_crawl_data),
                                'created_at': datetime.now().isoformat(),
                                'status': 'stopped'
                            },
                            'data': self.current_crawl_data
                        }, f, ensure_ascii=False, indent=2)
                    
                    self.log(f"📁 Dữ liệu được lưu tại: {filename}", '#FF9800')
                    messagebox.showwarning(
                        "Lưu thất bại",
                        f"Không thể upload lên Sheets.\nDữ liệu đã lưu tại:\n{filename}"
                    )
            
            try:
                await self.browser.close()
            except:
                pass
            try:
                await self.playwright.stop()
            except:
                pass
    
    async def crawl_single_location(self, page, location, category, limit, rating_filter=None):
        """Crawl 1 dia diem - Sử dụng hàm crawl đầy đủ thông tin"""
        from crawl_full_info import crawl_full_place_info
        
        all_results = []
        
        try:
            self.log(f"\n📍 {location} - {category}")
            
            self.log(f"  🔍 Thu thập URLs...", '#FFC107')
            
            # Truyen callback de kiem tra is_running
            def should_stop():
                return not self.is_running
            
            urls = await collect_all_urls_with_scroll(page, category, location, limit=limit, should_stop_callback=should_stop)
            self.log(f"  ✓ Tìm thấy {len(urls)} URLs", '#4CAF50')
            
            if len(urls) == 0:
                self.log(f"  ⚠ Không tìm thấy URL nào", '#FF9800')
                return all_results
            
            self.log(f"  📥 Crawl chi tiết đầy đủ thông tin...", '#FFC107')
            
            for i, url in enumerate(urls, 1):
                if not self.is_running:
                    break
                
                # Sử dụng hàm crawl đầy đủ thông tin
                place_data = await crawl_full_place_info(page, url, i)
                
                if place_data and place_data.get('name') and place_data['name'] != f'Địa điểm {i}':
                    # Clean data
                    for key in ['name', 'address', 'phone', 'website', 'hours']:
                        if key in place_data and place_data[key]:
                            place_data[key] = clean_text_for_sheets(place_data[key])
                    
                    # Loc theo rating neu co
                    if rating_filter and place_data.get('rating'):
                        try:
                            rating = float(place_data.get('rating', 0))
                            if rating < rating_filter[0] or rating > rating_filter[1]:
                                self.log(f"  [{i}/{len(urls)}] {place_data['name']} - Rating {rating} (Bỏ qua)", '#999')
                                continue
                        except:
                            self.log(f"  [{i}/{len(urls)}] {place_data['name']} - Không có rating (Bỏ qua)", '#999')
                            continue
                    
                    # Thêm thông tin bổ sung
                    place_data['category'] = category
                    place_data['location'] = location
                    place_data['crawled_at'] = datetime.now().isoformat()
                    all_results.append(place_data)
                    
                    rating_text = f" - ⭐{place_data.get('rating', 'N/A')}" if place_data.get('rating') else ""
                    self.log(f"  [{i}/{len(urls)}] {place_data['name']}{rating_text}", '#d4d4d4')
                else:
                    self.log(f"  [{i}/{len(urls)}] Không lấy được dữ liệu", '#FF9800')
            
            # CHI luu file tam, KHONG upload sheet
            if len(all_results) > 0:
                os.makedirs('data', exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"data/temp_{category.replace(' ', '_')}_{location.replace(' ', '_')}_{timestamp}.json"
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump({
                        'crawl_info': {
                            'query': category,
                            'location': location,
                            'category': category,
                            'total_crawled': len(all_results),
                            'created_at': datetime.now().isoformat(),
                            'full_info': True
                        },
                        'data': all_results
                    }, f, ensure_ascii=False, indent=2)
                
                self.log(f"  💾 Lưu file tạm: {filename}", '#9C27B0')
            
            return all_results
            
        except Exception as e:
            self.log(f"  ❌ Lỗi: {e}", '#f44336')
            return all_results
    
    def test_search_function(self):
        """Test chức năng tìm kiếm Google Maps"""
        if self.is_running:
            messagebox.showwarning("Cảnh báo", "Đang có crawl chạy, vui lòng dừng trước!")
            return
        
        # Lấy thông tin test
        location_text = self.location_entry.get().strip()
        category_text = self.category_entry.get().strip()
        
        # Kiểm tra placeholder
        if location_text == self.location_placeholder:
            location_text = "Hồ Chí Minh"
        if category_text == self.category_placeholder:
            category_text = "nhà hàng"
        
        if not location_text or not category_text:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập địa điểm và thể loại để test!")
            return
        
        self.log(f"\n🧪 TEST TÌM KIẾM", '#FF5722')
        self.log(f"📍 Địa điểm: {location_text}", '#FF5722')
        self.log(f"🏪 Thể loại: {category_text}", '#FF5722')
        self.log(f"{'='*50}", '#FF5722')
        
        # Disable nút test
        self.test_search_btn.config(state="disabled")
        self.progress_bar.start(10)
        
        # Chạy test trong thread
        thread = threading.Thread(target=self.run_test_search, args=(location_text, category_text))
        thread.daemon = True
        thread.start()
    
    def run_test_search(self, location, category):
        """Chạy test tìm kiếm trong thread"""
        try:
            asyncio.run(self.test_search_async(location, category))
        except Exception as e:
            self.log(f"❌ Lỗi test: {e}", '#f44336')
        finally:
            # Reset
            self.test_search_btn.config(state="normal")
            self.progress_bar.stop()
    
    async def test_search_async(self, location, category):
        """Test tìm kiếm async"""
        from fast_batch_crawler import collect_all_urls_with_scroll
        
        self.playwright = await async_playwright().start()
        
        # Tạo profile riêng cho test
        import os
        crawler_profile = os.path.join(os.getcwd(), 'edge_crawler_profile')
        os.makedirs(crawler_profile, exist_ok=True)
        
        self.log("🌐 Mở Edge để test...", '#FFC107')
        
        self.browser = await self.playwright.chromium.launch_persistent_context(
            crawler_profile,
            headless=False,
            channel="msedge",
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox'
            ],
            ignore_default_args=['--enable-automation'],
            viewport={'width': 1920, 'height': 1080}
        )
        
        page = self.browser.pages[0] if self.browser.pages else await self.browser.new_page()
        
        try:
            self.log("🔍 Bắt đầu test tìm kiếm...", '#FFC107')
            
            # Test với limit nhỏ
            urls = await collect_all_urls_with_scroll(page, category, location, limit=5)
            
            if len(urls) > 0:
                self.log(f"✅ TEST THÀNH CÔNG!", '#4CAF50')
                self.log(f"📍 Tìm thấy {len(urls)} URLs", '#4CAF50')
                self.log(f"🔗 URL đầu tiên: {urls[0][:100]}...", '#4CAF50')
                messagebox.showinfo("Test thành công", f"Tìm thấy {len(urls)} kết quả!\nChức năng tìm kiếm hoạt động bình thường.")
            else:
                self.log(f"❌ TEST THẤT BẠI!", '#f44336')
                self.log(f"⚠️ Không tìm thấy kết quả nào", '#f44336')
                messagebox.showwarning("Test thất bại", "Không tìm thấy kết quả nào!\nVui lòng kiểm tra:\n1. Kết nối internet\n2. Từ khóa tìm kiếm\n3. Đăng nhập Google Maps")
                
        except Exception as e:
            self.log(f"❌ Lỗi test: {e}", '#f44336')
            messagebox.showerror("Lỗi test", f"Có lỗi xảy ra:\n{e}")
        
        finally:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            self.browser = None
            self.playwright = None

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernCrawlerUI(root)
    root.mainloop()
