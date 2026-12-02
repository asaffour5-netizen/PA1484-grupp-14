import sys
import time

import lvgl as lv
import network
import requests

from board_lvgl import start_board
from debug_log import log

from secrets import WIFI_SSID, WIFI_PASSWORD, TRAFIKLAB_API_KEY, RESROBOT_API_KEY


transport_types = [
            "Bus",
            "Train",
            "Ferry",
            "All"
        ]

class Application:
    def __init__(self):
        # starts display and touchscreen
        self.display, self.touch, self.handler = start_board()
        # default transport and theme settings
        self.tile1_dark = False
        self.tile2_dark = False
        self.tile3_dark = False
        self.tile4_dark = False
        self.tile5_dark = False
        self.selected_transport = "Bus"
        # Creates the screens, loads the stop list and restores saved settings
        self.create_ui()
        self.load_stops()
        self.load_settings()
        # connects to Wifi and loads live departures
        self.connect_wifi()
        self.refresh_departures()
        # automatically refreshes departures every 60 sec.
        self.refresh_timer = lv.timer_create(self.auto_refresh, 60000, None)
        log("student application ready")

    def fix_text(self, text):
        # replaces unsupported characters
        text = text.replace("å", "a")
        text = text.replace("ä", "a")
        text = text.replace("ö", "o")
        text = text.replace("Å", "A")
        text = text.replace("Ä", "A")
        text = text.replace("Ö", "O")
        text = text.replace("ø", "o")
        text = text.replace("Ø", "O")
        text = text.replace("é", "e")
        text = text.replace("É", "E")
        text = text.replace(" (Karlskrona kn)", "")
        return text

    def load_stops(self):
        # reads all karlskorna stops from the local stop file
        self.stops = []
        file = open("karlskrona_stops.txt", "r")
        for line in file:
            line = line.strip()
            if line != "":
                parts = line.split(";")
                stop_name = self.fix_text(parts[0])
                stop_id = parts[1]
                self.stops.append((stop_name, stop_id))
        file.close()
        # creates dropdown menu from all loaded stops
        stop_options = ""
        for stop in self.stops:
            stop_options += stop[0] + "\n"

        self.stop_dropdown.set_options(stop_options)
        self.from_dropdown.set_options(stop_options)
        self.to_dropdown.set_options(stop_options)
        # These lists start with all stops
        # and are filtered when a letter is selected
        self.filtered_stops = self.stops
        self.filtered_from_stops = self.stops
        self.filtered_to_stops = self.stops
        log("Stops loaded: " + str(len(self.stops)))

    def stop_letter_changed(self, _event):
        # filters the stop list using the selected first letter
        selected_index = self.stop_letter_dropdown.get_selected()
        if selected_index == 0:
            selected_letter = "All"
        else:
            # Converts dropdown index to a letter: 1 = A, 2 = B, etc.
            selected_letter = chr(64 + selected_index)

        self.filtered_stops = []
        stop_options = ""
        for stop in self.stops:
            stop_name = stop[0]
            if (
                selected_letter == "All"
                or stop_name.upper().startswith(selected_letter)
            ):
                self.filtered_stops.append(stop)
                stop_options += stop_name + "\n"

        if len(self.filtered_stops) == 0:
            stop_options = "No stops"
        self.stop_dropdown.set_options(stop_options)

    def from_letter_changed(self, _event):
        # filters starting stops using the selected first letter
        selected_index = self.from_letter_dropdown.get_selected()
        if selected_index == 0:
            selected_letter = "All"
        else:
            # Converts dropdown index to a letter: 1 = A, 2 = B, etc.
            selected_letter = chr(64 + selected_index)

        self.filtered_from_stops = []
        stop_options = ""
        for stop in self.stops:
            stop_name = stop[0]
            if (
                selected_letter == "All"
                or stop_name.upper().startswith(selected_letter)
            ):
                self.filtered_from_stops.append(stop)
                stop_options += stop_name + "\n"

        if len(self.filtered_from_stops) == 0:
            stop_options = "No stops"

        self.from_dropdown.set_options(stop_options)

    def to_letter_changed(self, _event):
        # filters destination stops using the selected first letter
        selected_index = self.to_letter_dropdown.get_selected()
        if selected_index == 0:
            selected_letter = "All"
        else:
            # Converts dropdown index to a letter: 1 = A, 2 = B, etc.
            selected_letter = chr(64 + selected_index)

        self.filtered_to_stops = []
        stop_options = ""
        for stop in self.stops:
            stop_name = stop[0]
            if (
                selected_letter == "All"
                or stop_name.upper().startswith(selected_letter)
            ):
                self.filtered_to_stops.append(stop)
                stop_options += stop_name + "\n"

        if len(self.filtered_to_stops) == 0:
            stop_options = "No stops"

        self.to_dropdown.set_options(stop_options)
    
    def fetch_departures(self, stop_id):
        # Builds the Trafiklab realtime API request for the selected stop
        url = (
            "https://realtime-api.trafiklab.se/v1/departures/"
            + stop_id
            +"?key=" + TRAFIKLAB_API_KEY
        )
        # Requests live departure data
        try:
            response = requests.get(url)
            data = response.json()
            response.close()

            departures = data["departures"]
            departure_text = "Departures\n\n"

            shown_departures = 0
            # Converts the selected transport type to Trafiklab's transport mode
            if self.selected_transport == "Bus":
                wanted_mode = "BUS"
            elif self.selected_transport == "Train":
                wanted_mode = "TRAIN"
            elif self.selected_transport == "Ferry":
                wanted_mode = "BOAT"
            else:
                wanted_mode = "ALL"

            for departure in departures:
                transport_mode = departure["route"]["transport_mode"]
                if wanted_mode != "ALL" and transport_mode != wanted_mode:
                    continue

                time_value = departure["realtime"]
                # Uses scheduled time if realtime information is unavailable
                if time_value is None:
                    time_value = departure["scheduled"]

                time_text = time_value[11:16]
                line = departure["route"]["designation"]
                destination = departure["route"]["direction"]
                destination = self.fix_text(destination)
                delay = departure["delay"]
                # Determines departure status
                if departure["canceled"]:
                    status = "Canceled"
                elif delay >= 60:
                    delay_minutes = round(delay / 60)
                    status = "+" + str(delay_minutes) + " min"
                else:
                    status = "On time"

                departure_text += (
                    time_text + " Line "
                    + line + " "
                    + destination + " "
                    + status + "\n"
                )
                # Shows a maximum of five departures
                shown_departures += 1
                if shown_departures == 5:
                    break

            if shown_departures == 0:
                departure_text += "No departures found\n"
            departure_text += "\n\n\n\n<< Swipe >>"

            self.tile2_label.set_text(departure_text)
            self.live_status_label.set_text("Live data: OK")

        except Exception as error:
            log("Trafiklab error: %r" % error)
            self.live_status_label.set_text("Live data: Error")

    def refresh_departures(self):
        # Refreshes departures for the currently selected stop
        if len(self.filtered_stops) == 0:
            return
        selected_stop_index = self.stop_dropdown.get_selected()
        selected_stop = self.filtered_stops[selected_stop_index]
        stop_id = selected_stop[1]

        self.fetch_departures(stop_id)

    def auto_refresh(self, _timer):
        #Automatically refreshes every 60 sec by LVGL timer
        self.refresh_departures()
        log("Departures automatically refreshed")

    def manual_refresh(self, _event):
        # Refreshes departures when the user presses the Refresh button
        self.tile2_label.set_text(
            "Loading departures ....\n\n"
            "\n\n<< Swipe >>"
        )
        self.refresh_departures()
        log("Departures manually refreshed")

    def save_settings(self, _event):
        # Gets the selected stops from the currently filtered lists
        stop_selected_index = self.stop_dropdown.get_selected()
        from_selected_index = self.from_dropdown.get_selected()
        to_selected_index = self.to_dropdown.get_selected()

        selected_stop = self.filtered_stops[stop_selected_index]
        from_stop = self.filtered_from_stops[from_selected_index]
        to_stop = self.filtered_to_stops[to_selected_index]
        # Finds the original indexes so the settings can be restored later
        stop_index = self.stops.index(selected_stop)
        from_index = self.stops.index(from_stop)
        to_index = self.stops.index(to_stop)
        # Saves stop, transport, theme, From and To settings
        file = open("settings.txt", "w")
        file.write(str(stop_index) + "\n")
        file.write(str(self.transport_dropdown.get_selected()) + "\n")
        file.write(str(self.theme_dropdown.get_selected()) + "\n")
        file.write(str(from_index) + "\n")
        file.write(str(to_index) + "\n")
        file.close()
        log("Settings saved")

    def load_settings(self):
        # Loads previously saved default settings
        try:
            file = open("settings.txt", "r")
            lines = file.readlines()
            file.close()

            stop_index = int(lines[0].strip())
            transport_index = int(lines[1].strip())
            theme_index = int(lines[2].strip())
            from_index = int(lines[3].strip())
            to_index = int(lines[4].strip())
            # Resets letter filters before restoring the saved stop indexes
            self.stop_letter_dropdown.set_selected(0)
            self.from_letter_dropdown.set_selected(0)
            self.to_letter_dropdown.set_selected(0)
            # Restores the full stop lists after resetting the letter filters
            self.filtered_stops = self.stops
            self.filtered_from_stops = self.stops
            self.filtered_to_stops = self.stops
            stop_options = ""
            for stop in self.stops:
                stop_options += stop[0] + "\n"
            self.stop_dropdown.set_options(stop_options)
            self.from_dropdown.set_options(stop_options)
            self.to_dropdown.set_options(stop_options)
            # Restores the saved dropdown selections
            self.stop_dropdown.set_selected(stop_index)
            self.transport_dropdown.set_selected(transport_index)
            self.theme_dropdown.set_selected(theme_index)
            self.from_dropdown.set_selected(from_index)
            self.to_dropdown.set_selected(to_index)

            self.selected_transport = transport_types[transport_index]
            # Restores the saved theme
            if theme_index == 0:
                self.set_theme(False)
            else:
                self.set_theme(True)

            log("Settings loaded")

        except Exception as error:
            log("No saved settings: %r" % error)

    def reset_settings(self, _event):
        # Restores the last saved settings
        self.load_settings()
        self.refresh_departures()
        log("Settings reset")

    def search_journey(self, _event):
        # Gets the selected starting stop and destination
        from_index = self.from_dropdown.get_selected()
        to_index = self.to_dropdown.get_selected()
        if (
            len(self.filtered_from_stops) == 0
            or len(self.filtered_to_stops) == 0
        ):
            log("No stop available for selected letter")
            return
        from_stop = self.filtered_from_stops[from_index]
        to_stop = self.filtered_to_stops[to_index]
        from_name = from_stop[0]
        from_id = from_stop[1]
        to_name = to_stop[0]
        to_id = to_stop[1]

        if from_id == to_id:
            log("Start and destination cannot be the same")
            self.tile5_label.set_text(
                "Journey Results:\n\n\n"
                "Start and destination\n"
                "cannot be the same\n\n\n\n"
                "<< Swipe"
            )
            self.tileview.set_tile(self.tile5, True)
            return

        log("Searching journey: " + from_name + " -> " + to_name)
        # Builds the ResRobot journey search request
        url = (
            "https://api.resrobot.se/v2.1/trip?format=json&originId="
            + from_id + "&destId=" + to_id
            + "&numF=5&accessId=" + RESROBOT_API_KEY
        )
        try:
            response = requests.get(url)
            data = response.json()
            response.close()
            # Finds the journey that arrives earliest at the final destination
            best_journey = None
            best_arrival = None

            journeys = data["Trip"]
            for journey in journeys:
                arrival_date = journey["Destination"]["date"]
                arrival_time = journey["Destination"]["time"]
                # Combines date and time so journeys on different days
                # can be compared correctly
                arrival = arrival_date + " " + arrival_time

                if best_arrival is None or arrival < best_arrival:
                    best_arrival = arrival
                    best_journey = journey

            arrival_date = best_journey["Destination"]["date"]
            arrival_time = best_journey["Destination"]["time"][0:5]

            journey_text = "Journey Results:\n\n"
            # Builds the result text from every leg of the best journey
            legs = best_journey["LegList"]["Leg"]
            for leg in legs:
                leg_type = leg["type"]
                origin = leg["Origin"]
                destination = leg["Destination"]
                origin_name = self.fix_text(origin["name"])
                destination_name = self.fix_text(destination["name"])
                departure_time = origin["time"][0:5]
                # Public transport leg, for example bus or train
                if leg_type == "JNY":
                    line = str(leg["number"])
                    leg_text = (
                        departure_time
                        + " Line "
                        + line
                        + " "
                        + origin_name
                        + " -> "
                        + destination_name
                    )
                    journey_text += (leg_text + "\n")
                # Walking part of the journey
                elif leg_type == "WALK":
                    leg_text = (
                        departure_time
                        + " Walk "
                        + origin_name
                        + " -> "
                        + destination_name
                    )
                    journey_text += (leg_text + "\n")

            journey_text += (
                "Arrival: "
                + arrival_date
                + " "
                + arrival_time
                + "\n\n"
            )
            print(journey_text)
            journey_text += ("\n<< Swipe")
            self.tile5_label.set_style_text_font(lv.font_montserrat_16, 0)
            self.tile5_label.align(lv.ALIGN.TOP_LEFT, 20, 20)
            self.tile5_label.set_text(journey_text)
            self.tileview.set_tile(self.tile5, True)

        except Exception as error:
            log("Journey search error: %r" % error)
            self.tile5_label.set_text(
                "Journey Results:\n\n\n\n"
                "Journey search failed\n\n\n"
                "<< Swipe"
            )
            # Automatically opens the Journey Results screen
            self.tileview.set_tile(self.tile5, True)
    
    @staticmethod
    def apply_tile_colors(tile, label, dark):
        # Applies light or dark colors to a tile and its label
        tile.set_style_bg_opa(lv.OPA.COVER, 0)
        tile.set_style_bg_color(
            lv.color_hex(0x000000 if dark else 0xFFFFFF), 0
        )
        label.set_style_text_color(
            lv.color_hex(0xFFFFFF if dark else 0x000000), 0
        )

    def on_tile_clicked(self, _event):
        # Switches between light and dark theme when a tile is clicked
        self.tile1_dark = not self.tile1_dark
        self.tile2_dark = not self.tile2_dark
        self.tile3_dark = not self.tile3_dark
        self.tile4_dark = not self.tile4_dark
        self.tile5_dark = not self.tile5_dark
        self.apply_tile_colors(self.tile1, self.tile1_label, self.tile1_dark)
        self.apply_tile_colors(self.tile2, self.tile2_label, self.tile2_dark)
        self.apply_tile_colors(self.tile3, self.tile3_label, self.tile3_dark)
        self.apply_tile_colors(self.tile4, self.tile4_label, self.tile4_dark)
        self.apply_tile_colors(self.tile5, self.tile5_label, self.tile5_dark)
        self.apply_tile_colors(self.tile3, self.wifi_status_label, self.tile3_dark)
        self.apply_tile_colors(self.tile3, self.live_status_label, self.tile3_dark)
        self.apply_tile_colors(self.tile3, self.attribution_label, self.tile3_dark)

        if self.tile1_dark:
            self.theme_dropdown.set_selected(1)
        else:
            self.theme_dropdown.set_selected(0)

    def set_theme(self, dark):
        # Applies the selected theme to all application screens
        self.tile1_dark = dark
        self.tile2_dark = dark
        self.tile3_dark = dark
        self.tile4_dark = dark
        self.tile5_dark = dark

        self.apply_tile_colors(self.tile1, self.tile1_label, dark)
        self.apply_tile_colors(self.tile2, self.tile2_label, dark)
        self.apply_tile_colors(self.tile3, self.tile3_label, dark)
        self.apply_tile_colors(self.tile4, self.tile4_label, dark)
        self.apply_tile_colors(self.tile5, self.tile5_label, dark)
        self.apply_tile_colors(self.tile3, self.wifi_status_label, dark)
        self.apply_tile_colors(self.tile3, self.live_status_label, dark)
        self.apply_tile_colors(self.tile3, self.attribution_label, dark)

    def theme_changed(self, _event):
        # Changes theme from the Settings dropdown
        selected_index = self.theme_dropdown.get_selected()
        if selected_index == 0:
            self.set_theme(False)
        else:
            self.set_theme(True)

    def stop_changed(self, _event):
        # Loads departures when the user selects another stop
        selected_index = self.stop_dropdown.get_selected()
        selected_stop = self.filtered_stops[selected_index]
        stop_name = selected_stop[0]
        stop_id = selected_stop[1]
        log("Selected stop: " + stop_name)

        self.tile2_label.set_text("Loading departures ....\n\n" + "\n\n<< Swipe >>")
        self.fetch_departures(stop_id)

    def transport_changed(self, _event):
        # Refreshes departures when the transport type changes
        selected_index = self.transport_dropdown.get_selected()
        self.selected_transport = transport_types[selected_index]

        self.tile2_label.set_text(
            "Loading departures ....\n\n"
            "\n\n<< Swipe >>"
        )

        self.refresh_departures()

    def create_ui(self):
        # Creates the main tile navigation
        self.tileview = lv.tileview(lv.screen_active())
        self.tileview.set_size(600, 450)
        self.tileview.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)

        self.tile1 = self.tileview.add_tile(0, 0, lv.DIR.RIGHT)
        self.tile2 = self.tileview.add_tile(1, 0, lv.DIR.LEFT | lv.DIR.RIGHT)
        self.tile3 = self.tileview.add_tile(2, 0, lv.DIR.LEFT | lv.DIR.RIGHT)
        self.tile4 = self.tileview.add_tile(3, 0, lv.DIR.LEFT | lv.DIR.RIGHT)
        self.tile5 = self.tileview.add_tile(4, 0, lv.DIR.LEFT)
        # Tile 1: Start screen
        self.tile1_label = lv.label(self.tile1)
        self.tile1_label.set_text(
            "Public Transport Information\n\n"
            "Version 1.0\n\n"
            "(Group 14)\n"
            "Fadi Jabali\n"
            "Shahd Albader\n"
            "Molham Saffour\n"
            "Harout Kansabedien\n"
            "Emil Gazal\n\n\n"
            "Swipe >>"
        )
        self.tile1_label.set_style_text_font(lv.font_montserrat_28, 0)
        self.tile1_label.center()
        self.apply_tile_colors(self.tile1, self.tile1_label, False)
        self.tile1.add_event_cb(
            self.on_tile_clicked, lv.EVENT.CLICKED, None
        )
        # Tile 2: Departure screen
        self.tile2_label = lv.label(self.tile2)
        self.tile2_label.set_text("Loading departures ....\n\n" + "\n\n<< Swipe >>")
        self.tile2_label.set_style_text_font(lv.font_montserrat_20, 0)
        self.tile2_label.center()
        self.apply_tile_colors(self.tile2, self.tile2_label, False)
        self.tile2.add_flag(lv.obj.FLAG.CLICKABLE)
        self.tile2.add_event_cb(
            self.on_tile_clicked, lv.EVENT.CLICKED, None
        )
        # Tile 3: Settings screen
        self.tile3_label = lv.label(self.tile3)
        self.tile3_label.set_text(
            "Settings\n"
            "Select Stop:\n\n\n"
            "Transport Type:\n\n\n"
            "Theme:\n\n\n"
            "<< Swipe"
        )
        self.tile3_label.set_style_text_font(lv.font_montserrat_28, 0)
        self.tile3_label.center()
        self.apply_tile_colors(self.tile3, self.tile3_label, False)
        self.tile3.add_event_cb(
            self.on_tile_clicked, lv.EVENT.CLICKED, None
        )

        self.stop_letter_dropdown = lv.dropdown(self.tile3)
        self.stop_letter_dropdown.set_options(
            "All\n"
            "A\nB\nC\nD\nE\nF\nG\nH\nI\nJ\nK\nL\nM\n"
            "N\nO\nP\nQ\nR\nS\nT\nU\nV\nW\nX\nY\nZ"
        )
        self.stop_letter_dropdown.set_width(100)
        self.stop_letter_dropdown.center()
        self.stop_letter_dropdown.set_x(-170)
        self.stop_letter_dropdown.set_y(-80)
        self.stop_letter_dropdown.add_event_cb(
            self.stop_letter_changed,lv.EVENT.VALUE_CHANGED, None
        )
        
        self.stop_dropdown = lv.dropdown(self.tile3)
        self.stop_dropdown.set_width(250)
        self.stop_dropdown.center()
        self.stop_dropdown.set_y(-80)
        self.stop_dropdown.add_event_cb(
            self.stop_changed, lv.EVENT.VALUE_CHANGED, None
        )

        self.transport_dropdown = lv.dropdown(self.tile3)
        self.transport_dropdown.set_options(
            "Bus\n"
            "Train\n"
            "Ferry\n"
            "All"
        )
        self.transport_dropdown.set_width(250)
        self.transport_dropdown.center()
        self.transport_dropdown.set_y(10)
        self.transport_dropdown.add_event_cb(
            self.transport_changed, lv.EVENT.VALUE_CHANGED, None
        )

        self.theme_dropdown = lv.dropdown(self.tile3)
        self.theme_dropdown.set_options(
            "Light\n"
            "Dark"
        )
        self.theme_dropdown.set_width(250)
        self.theme_dropdown.center()
        self.theme_dropdown.set_y(100)
        self.theme_dropdown.add_event_cb(
            self.theme_changed, lv.EVENT.VALUE_CHANGED, None
        )

        self.wifi_status_label = lv.label(self.tile3)
        self.wifi_status_label.set_text("Wi-Fi: Connecting...")
        self.wifi_status_label.set_style_text_font(lv.font_montserrat_20, 0)
        self.wifi_status_label.align(lv.ALIGN.TOP_LEFT, 15, 15)
        self.apply_tile_colors(self.tile3, self.wifi_status_label, False)

        self.live_status_label = lv.label(self.tile3)
        self.live_status_label.set_text("Live data: Waiting")
        self.live_status_label.set_style_text_font(lv.font_montserrat_20, 0)
        self.live_status_label.align(lv.ALIGN.TOP_LEFT, 15, 45)
        self.apply_tile_colors(self.tile3, self.live_status_label, False)

        self.save_button = lv.obj(self.tile3)
        self.save_button.set_size(160, 70)
        self.save_button.align(lv.ALIGN.TOP_RIGHT, -10, 20)
        self.save_button.add_flag(lv.obj.FLAG.CLICKABLE)
        self.save_button.add_event_cb(self.save_settings, lv.EVENT.CLICKED, None)
        self.save_button_label = lv.label(self.save_button)
        self.save_button_label.set_text("Save")
        self.save_button_label.center()

        self.reset_button = lv.obj(self.tile3)
        self.reset_button.set_size(160, 70)
        self.reset_button.align(lv.ALIGN.TOP_RIGHT, -10, 100)
        self.reset_button.add_flag(lv.obj.FLAG.CLICKABLE)
        self.reset_button.add_event_cb(self.reset_settings, lv.EVENT.CLICKED, None)
        self.reset_button_label = lv.label(self.reset_button)
        self.reset_button_label.set_text("Reset")
        self.reset_button_label.center()

        self.refresh_button = lv.obj(self.tile3)
        self.refresh_button.set_size(160, 70)
        self.refresh_button.align(lv.ALIGN.TOP_RIGHT, -10, 180)
        self.refresh_button.add_flag(lv.obj.FLAG.CLICKABLE)
        self.refresh_button.add_event_cb(
            self.manual_refresh, lv.EVENT.CLICKED, None
        )
        self.refresh_button_label = lv.label(self.refresh_button)
        self.refresh_button_label.set_text("Refresh")
        self.refresh_button_label.center()

        self.attribution_label = lv.label(self.tile3)
        self.attribution_label.set_text("Data from Trafiklab.se")
        self.attribution_label.set_style_text_font(lv.font_montserrat_14, 0)
        self.attribution_label.align(lv.ALIGN.BOTTOM_RIGHT, -10, -10)
        self.apply_tile_colors(self.tile3, self.attribution_label, False)
        # Tile 4: Journey selection screen
        self.tile4_label = lv.label(self.tile4)
        self.tile4_label.set_text(
            "Journey Selection:\n\n"
            "From:\n\n\n"
            "To:\n\n\n"
            "Search:\n\n\n\n" 
            "<< Swipe")
        self.tile4_label.set_style_text_font(lv.font_montserrat_28, 0)
        self.tile4_label.center()
        self.apply_tile_colors(self.tile4, self.tile4_label, False)
        self.tile4.add_flag(lv.obj.FLAG.CLICKABLE)
        self.tile4.add_event_cb(self.on_tile_clicked, lv.EVENT.CLICKED, None)

        self.from_dropdown = lv.dropdown(self.tile4)
        self.from_dropdown.set_width(250)
        self.from_dropdown.center()
        self.from_dropdown.set_y(-80)

        self.from_letter_dropdown = lv.dropdown(self.tile4)
        self.from_letter_dropdown.set_options(
            "All\n"
            "A\nB\nC\nD\nE\nF\nG\nH\nI\nJ\nK\nL\nM\n"
            "N\nO\nP\nQ\nR\nS\nT\nU\nV\nW\nX\nY\nZ"
        )
        self.from_letter_dropdown.set_width(90)
        self.from_letter_dropdown.center()
        self.from_letter_dropdown.set_x(-180)
        self.from_letter_dropdown.set_y(-80)
        self.from_letter_dropdown.add_event_cb(
            self.from_letter_changed, lv.EVENT.VALUE_CHANGED, None
        )

        self.to_dropdown = lv.dropdown(self.tile4)
        self.to_dropdown.set_width(250)
        self.to_dropdown.center()
        self.to_dropdown.set_y(10)

        self.to_letter_dropdown = lv.dropdown(self.tile4)
        self.to_letter_dropdown.set_options(
            "All\n"
            "A\nB\nC\nD\nE\nF\nG\nH\nI\nJ\nK\nL\nM\n"
            "N\nO\nP\nQ\nR\nS\nT\nU\nV\nW\nX\nY\nZ"
        )
        self.to_letter_dropdown.set_width(90)
        self.to_letter_dropdown.center()
        self.to_letter_dropdown.set_x(-180)
        self.to_letter_dropdown.set_y(10)
        self.to_letter_dropdown.add_event_cb(
            self.to_letter_changed, lv.EVENT.VALUE_CHANGED, None
        )

        self.search_button = lv.obj(self.tile4)
        self.search_button.set_size(160, 70)
        self.search_button.center()
        self.search_button.set_y(120)
        self.search_button.add_flag(lv.obj.FLAG.CLICKABLE)
        self.search_button.add_event_cb(self.search_journey, lv.EVENT.CLICKED, None)
        self.search_button_label = lv.label(self.search_button)
        self.search_button_label.set_text("Search")
        self.search_button_label.center()
        # Tile 5: Journey results screen
        self.tile5_label = lv.label(self.tile5)
        self.tile5_label.set_text(
            "Journey Results:\n\n\n\n"
            "Search for a journey first\n\n\n\n"
            "<< Swipe"
        )
        self.tile5_label.set_style_text_font(lv.font_montserrat_28, 0)
        self.tile5_label.center()
        self.apply_tile_colors(self.tile5, self.tile5_label, False)
        self.tile5.add_flag(lv.obj.FLAG.CLICKABLE)
        self.tile5.add_event_cb(self.on_tile_clicked, lv.EVENT.CLICKED, None)

    def connect_wifi(self):
        # connects the ESP32 to the Wifi
        log("connecting to Wi-Fi SSID: " + WIFI_SSID)
        self.station = network.WLAN(network.STA_IF)
        self.station.active(True)
        self.station.connect(WIFI_SSID, WIFI_PASSWORD)
        started = time.ticks_ms()
        # Waits up to 15 seconds for a connection
        while (not self.station.isconnected() and
               time.ticks_diff(time.ticks_ms(), started) < 15_000):
            time.sleep_ms(250)
        if self.station.isconnected():
            log("Wi-Fi connected")
            self.wifi_status_label.set_text("Wi-Fi: Connected")
        else:
            log("Wi-Fi could not connect (timeout)")
            self.wifi_status_label.set_text("Wi-Fi: Disconnected")
# Starts the application
try:
    app = Application()
except Exception as error:
    log("FATAL: %r" % (error,))
    sys.print_exception(error)
    raise
