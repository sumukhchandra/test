from ai_core.brains.knowledge_brain import KnowledgeBrain
from ai_core.brains.helper_brain import HelperBrain
from ai_core.brains.control_brain import ControlBrain

class FinalizerBrain:
    def __init__(self):
        print("[Finalizer Brain] Initializing The One Above All...")
        self.knowledge = KnowledgeBrain()
        self.helper = HelperBrain()
        self.control = ControlBrain()
        
    def execute(self, user_command):
        """
        Main Loop: User -> Knowledge -> (Optional Helper) -> Finalizer -> Control
        Returns: (success_bool, response_message)
        """
        print(f"[Finalizer] Orchestrating: '{user_command}'")
        
        # 1. Ask Knowledge Brain (What does user want?)
        # Returns: (verbal_instruction, action_dict)
        verbal_plan, action_data = self.knowledge.think(user_command)
        
        if not action_data or action_data.get("action") == "unknown":
            return False, "I didn't understand that command."
            
        if not action_data or action_data.get("action") == "unknown":
            return False, "I didn't understand that command."
            
        print(f"[Finalizer] Intent: {action_data}")
        
        # 2. Refine Plan with Vision (If needed)
        # Check if action requires finding something on screen
        # For MVP, we'll do simple keyword checks or strict action types
        final_actions = []
        
        # --- PLAN REFINEMENT ---
        # --- SCREEN ACTIONS ---
        if action_data.get("action") == "click_text": 
            target_text = action_data.get("target")
            coords = self.helper.find_text_on_screen(target_text)
            if coords:
                final_actions.append({"action": "click_at", "x": coords[0], "y": coords[1]})
            else:
                return False, f"I looked for '{target_text}' but couldn't see it via OCR."

        elif action_data.get("action") == "screen_search":
            query = action_data.get("query")
            # 1. Search for Search Button
            candidates = ["search", "find", "meta ai"]
            coords = None
            for c in candidates:
                coords = self.helper.find_text_on_screen(c)
                if coords: break
            
            if coords:
                print(f"[Finalizer] Orchestrating Search for '{query}'")
                final_actions.append({"action": "click_at", "x": coords[0], "y": coords[1]})
                final_actions.append({"action": "wait", "duration": 0.5}) 
                final_actions.append({"action": "type", "text": query})
                final_actions.append({"action": "wait", "duration": 1.5}) # Wait for results
                
                # 2. Look for the RESULT (The Option)
                # We need a way to perform a mid-stream visual check.
                # Since final_actions is a pre-calculated list, we can't easily perform a check *during* execution 
                # unless ControlBrain supports it or we break execution here.
                # CURRENT LIMITATION: ControlBrain executes a LIST. It doesn't feedback mid-stream.
                # FIX: We must split execution or make ControlBrain smarter. 
                # EASIER FIX FOR MVP: We blindly add a "click_text" action for the query? 
                # No, coordinates are unknown until we type.
                
                # REAL FIX: We need to execute the SEARCH part first, then LOOK, then CLICK.
                # This requires breaking the "plan then act" model slightly or doing it inside execute().
                
                # Execute Part 1 (Search & Type)
                self.control.act(final_actions)
                final_actions = [] # Clear for Part 2
                
                # Part 2: Look for Result
                print(f"[Finalizer] Looking for result option '{query}'...")
                matches = self.helper.find_all_text_on_screen(query)
                target_coords = None
                
                if matches:
                    # Heuristic: Avoid clicking the search bar again.
                    # Usually the search bar is the first match (top of screen).
                    # We pick the second match if available.
                    if len(matches) > 1:
                        target_coords = matches[1]
                        print(f"[Finalizer] Multiple matches found. Picking second match at {target_coords} (avoiding top bar).")
                    else:
                        target_coords = matches[0]
                        
                if target_coords:
                     final_actions.append({"action": "click_at", "x": target_coords[0], "y": target_coords[1]})
                else:
                     print(f"[Finalizer] Result '{query}' not seen. Pressing Enter.")
                     final_actions.append({"action": "press", "key": "enter"})
            else:
                # FALLBACK: Blind Search (Win Key + Type)
                print(f"[Finalizer] Search Button NOT FOUND. Using Blind Strategy.")
                final_actions.append({"action": "press", "keys": "win"})
                final_actions.append({"action": "wait", "duration": 1.0})
                final_actions.append({"action": "type", "text": query})
                final_actions.append({"action": "wait", "duration": 1.5})
                final_actions.append({"action": "press", "keys": "enter"})



        elif action_data.get("action") == "play_music":
            app = action_data.get("app", "Spotify")
            song = action_data.get("song", "")
            
            print(f"[Finalizer] Orchestrating Music: '{song}' on '{app}'")
            
            # 1. Open App
            self.control.act({"action": "open_app", "app": app})
            # Wait EXTRA long for heavy apps like Spotify
            self.control.act({"action": "wait", "duration": 8.0}) 
            
            if not song:
                return True, f"Opened {app}. Resuming music..."
            
            # 2. Search for the Song (Reuse Search Logic)
            # Find "Search" button
            candidates = ["search", "find"]
            coords = None
            for c in candidates:
                coords = self.helper.find_text_on_screen(c)
                if coords: break
            
            # Fallback for Spotify specifically (Ctrl+L usually works or just typing if focused?)
            # But let's stick to Vision -> Blind Fallback
            if coords:
                final_actions.append({"action": "click_at", "x": coords[0], "y": coords[1]})
            else:
                # Blind Fallback: Ctrl+L (Spotify Search) or / (YouTube)
                print("[Finalizer] Search button not found. Trying blind shortcuts.")
                if "spotify" in app.lower():
                    # Force focus? No easy way blindly.
                    final_actions.append({"action": "wait", "duration": 1.0})
                    final_actions.append({"action": "press", "keys": ["ctrl", "l"]})
                    final_actions.append({"action": "wait", "duration": 1.0})
                else:
                    final_actions.append({"action": "press", "key": "/"}) # YouTube shortcut
            
            # Type Song
            final_actions.append({"action": "wait", "duration": 0.5})
            final_actions.append({"action": "type", "text": song})
            final_actions.append({"action": "wait", "duration": 1.5})
            
            # Execute Phase 1 (Search)
            self.control.act(final_actions)
            final_actions = []
            
            # 3. Find Result & Click
            print(f"[Finalizer] Looking for song '{song}'...")
            matches = self.helper.find_all_text_on_screen(song)
            target_coords = None
            
            if matches:
                # Pick 2nd match if available (avoid search bar text)
                if len(matches) > 1:
                     target_coords = matches[1]
                else:
                     target_coords = matches[0]
            
            if target_coords:
                 final_actions.append({"action": "click_at", "x": target_coords[0], "y": target_coords[1]})
            else:
                 # Fallback: Just Enter (might pick top result)
                 print(f"[Finalizer] Song '{song}' visual match failed. Pressing Enter.")
                 final_actions.append({"action": "press", "key": "enter"})

        elif action_data.get("action") == "send_message":
            recipient = action_data.get("recipient")
            message = action_data.get("message")
            app = action_data.get("app")
            
            
            if app:
                self.control.act({"action": "open_app", "app": app})
                # Wait EXTRA long for WhatsApp to open and load chats
                self.control.act({"action": "wait", "duration": 8.0})
            
            # 1. Search for Recipient
            # If we just opened the app, we can use "Ctrl+F" (Blind Search) which is faster and reliable
            # than looking for a search button visually.
            if app:
                print(f"[Finalizer] App '{app}' opened. Using Ctrl+F to search.")
                part1 = [
                    {"action": "wait", "duration": 1.0}, # Stabilization wait
                    {"action": "press", "keys": ["ctrl", "f"]}, # Focus Search
                    {"action": "wait", "duration": 1.0},
                    {"action": "type", "text": recipient},
                    {"action": "wait", "duration": 3.0} # Wait for search results
                ]
                self.control.act(part1)
                
                # Part 2: Select Result (Blindly use Keyboard)
                print(f"[Finalizer] Selecting result for '{recipient}' via Keyboard...")
                part2 = []
                part2.append({"action": "press", "key": "down"}) 
                part2.append({"action": "wait", "duration": 0.5})
                part2.append({"action": "press", "key": "enter"})
                
                # Part 3: Type Message
                part2.append({"action": "wait", "duration": 2.0}) # Wait for chat to open
                part2.append({"action": "type", "text": message})
                part2.append({"action": "wait", "duration": 0.5})
                part2.append({"action": "press", "key": "enter"})
                
                final_actions = part2
                
            else:
                # OLD LOGIC (Global Search or Unknown State)
                candidates = ["search", "find", "meta ai"]
                coords = None
                for c in candidates:
                    coords = self.helper.find_text_on_screen(c)
                    if coords: break
                
                if coords:
                    print(f"[Finalizer] Orchestrating Visual Message to {recipient}")
                    part1 = [
                        {"action": "click_at", "x": coords[0], "y": coords[1]},
                        {"action": "wait", "duration": 0.5},
                        {"action": "type", "text": recipient},
                        {"action": "wait", "duration": 1.5}
                    ]
                    self.control.act(part1)
                    
                    # Part 2: Select Result (Blindly use Keyboard)
                    print(f"[Finalizer] Selecting result for '{recipient}' via Keyboard...")
                    part2 = []
                    part2.append({"action": "press", "key": "down"}) 
                    part2.append({"action": "wait", "duration": 0.5})
                    part2.append({"action": "press", "key": "enter"})
                    
                     # Part 3: Type Message
                    part2.append({"action": "wait", "duration": 1.5})
                    part2.append({"action": "type", "text": message})
                    part2.append({"action": "press", "key": "enter"})
                    
                    final_actions = part2
                else:
                    # Fallback: Try to find Recipient Name directly (if contact is already visible)
                    coords = self.helper.find_text_on_screen(recipient)
                    if coords:
                        final_actions.append({"action": "press", "key": "enter"})
                    else:
                        # Blind Fallback: Windows Search -> Type Name -> Enter -> Type Message
                        print(f"[Finalizer] Vision failed for '{recipient}'. Using Blind Windows Search.")
                        final_actions.append({"action": "press", "key": "win"})
                        final_actions.append({"action": "wait", "duration": 0.5})
                        final_actions.append({"action": "type", "text": recipient})
                        final_actions.append({"action": "wait", "duration": 1.5})
                        final_actions.append({"action": "press", "key": "enter"})
                        final_actions.append({"action": "wait", "duration": 2.0}) # Wait for chat/app
                        final_actions.append({"action": "type", "text": message})
                        final_actions.append({"action": "press", "key": "enter"})

        else:
            # Standard "Blind" Actions (Open App, Type, etc.)
            # Just pass the action_data directly if Control knows it, 
            # Or convert verbal_plan? 
            # ControlBrain expects specific keys. KnowledgeBrain returns mapped action_dicts.
            # We trust KnowledgeBrain's action_data output format matches ControlBrain's expectation
            # (See NLU Action Dicts vs ControlBrain checks).
            
            final_actions.append(action_data)
            
        # 3. Execute
        success, logs = self.control.act(final_actions)
        
        # 4. Final Report
        if success:
            return True, f"Done. {verbal_plan}"
        else:
            return False, f"Failed during execution. {logs[-1] if logs else ''}"
