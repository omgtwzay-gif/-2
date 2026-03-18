import os
import sys
import pygame
import yaml


WIDTH, HEIGHT = 1920, 1080

DIALOGUE_FRAME_SIZE = (1200, 300)
DIALOGUE_BOTTOM_PADDING = 10
DIALOGUE_FRAME_INNER_MARGIN_X = 40
DIALOGUE_NAME_OFFSET_Y = 20
DIALOGUE_TEXT_OFFSET_Y = 80

NAV_BUTTON_SIZE = (80, 80)
NAV_BUTTON_GAP = 20

SETTINGS_BUTTON_POS = (20, 20)
SETTINGS_BUTTON_SIZE = (100, 100)

FADE_IN_DURATION_MS = 450
TYPEWRITER_SPEED = 0.05

# Эффекты кнопок
BUTTON_HOVER_SCALE = 1.10
BUTTON_PRESS_SCALE = 0.92
BUTTON_PRESS_OFFSET_Y = 4


def find_assets_dir():
    base = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(base, "menu_assets")
    if os.path.isdir(candidate):
        return candidate
    return base


def find_files(asset_dir, exts):
    exts = tuple(exts)
    return [f for f in os.listdir(asset_dir) if f.lower().endswith(exts)]


class Button:
    def __init__(self, text, rect, font, image=None, callback=None):
        self.text = text
        self.rect = pygame.Rect(rect)
        self.font = font
        self.image = image
        self.callback = callback
        self.hover = False
        self.pressed = False
        self.press_time = 0
        self.press_duration = 100

    def draw(self, surf):
        current_time = pygame.time.get_ticks()
        
        if self.pressed:
            elapsed = current_time - self.press_time
            if elapsed < self.press_duration:
                scale = BUTTON_PRESS_SCALE
                offset_y = BUTTON_PRESS_OFFSET_Y
            else:
                self.pressed = False
                scale = BUTTON_HOVER_SCALE if self.hover else 1.0
                offset_y = 0
        elif self.hover:
            scale = BUTTON_HOVER_SCALE
            offset_y = 0
        else:
            scale = 1.0
            offset_y = 0

        if self.image:
            iw, ih = self.image.get_size()
            base_scale = min(self.rect.w / iw, self.rect.h / ih)
            new_w = max(1, int(iw * base_scale * scale))
            new_h = max(1, int(ih * base_scale * scale))
            img = pygame.transform.smoothscale(self.image, (new_w, new_h))
            
            px = self.rect.x + (self.rect.w - new_w) // 2
            py = self.rect.y + (self.rect.h - new_h) // 2 + offset_y
            
            if self.pressed:
                dark_surf = img.copy()
                dark_surf.fill((50, 50, 50), special_flags=pygame.BLEND_RGB_SUB)
                surf.blit(dark_surf, (px, py))
            else:
                surf.blit(img, (px, py))
            return
        else:
            rect = self.rect.copy()
            if self.pressed:
                rect.inflate_ip(int(-rect.w * 0.08), int(-rect.h * 0.08))
                rect.y += offset_y
                color = (120, 10, 10)
            elif self.hover:
                rect.inflate_ip(int(rect.w * 0.10), int(rect.h * 0.10))
                color = (220, 40, 40)
            else:
                color = (180, 20, 20)
            
            rect.center = (self.rect.centerx, self.rect.centery + offset_y)
            pygame.draw.rect(surf, color, rect, border_radius=6)

        txt = self.font.render(self.text, True, (255, 255, 255))
        tx = txt.get_rect(center=(self.rect.centerx, self.rect.centery + offset_y))
        surf.blit(txt, tx)

    def handle_event(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                self.pressed = True
                self.press_time = pygame.time.get_ticks()
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            if self.pressed and self.rect.collidepoint(ev.pos):
                if self.callback:
                    self.callback()
            self.pressed = False


class ImageButton:
    """Кнопка на основе изображения для меню паузы"""
    def __init__(self, image, rect):
        self.image = image
        self.rect = pygame.Rect(rect)
        self.hover = False
        self.pressed = False
        self.press_time = 0
        self.press_duration = 100

    def update(self, mouse_pos, mouse_pressed):
        self.hover = self.rect.collidepoint(mouse_pos)
    
    def draw(self, surf, mouse_pos):
        current_time = pygame.time.get_ticks()
        self.hover = self.rect.collidepoint(mouse_pos)
        
        if self.pressed:
            elapsed = current_time - self.press_time
            if elapsed < self.press_duration:
                scale = BUTTON_PRESS_SCALE
                offset_y = BUTTON_PRESS_OFFSET_Y
            else:
                self.pressed = False
                scale = BUTTON_HOVER_SCALE if self.hover else 1.0
                offset_y = 0
        elif self.hover:
            scale = BUTTON_HOVER_SCALE
            offset_y = 0
        else:
            scale = 1.0
            offset_y = 0
        
        new_w = max(1, int(self.rect.w * scale))
        new_h = max(1, int(self.rect.h * scale))
        scaled_img = pygame.transform.smoothscale(self.image, (new_w, new_h))
        
        px = self.rect.x + (self.rect.w - new_w) // 2
        py = self.rect.y + (self.rect.h - new_h) // 2 + offset_y
        
        if self.pressed:
            dark_surf = scaled_img.copy()
            dark_surf.fill((60, 60, 60), special_flags=pygame.BLEND_RGB_SUB)
            surf.blit(dark_surf, (px, py))
        else:
            surf.blit(scaled_img, (px, py))
    
    def handle_click(self, pos):
        """Возвращает True если клик был по кнопке"""
        if self.rect.collidepoint(pos):
            self.pressed = True
            self.press_time = pygame.time.get_ticks()
            return True
        return False
    
    def is_clicked(self, pos):
        """Проверка клика для вызова действия"""
        return self.rect.collidepoint(pos)


def load_assets(asset_dir):
    imgs = find_files(asset_dir, ('.png', '.jpg', '.jpeg'))
    fonts = find_files(asset_dir, ('.ttf', '.otf'))

    name_map = {n.lower(): os.path.join(asset_dir, n) for n in imgs}

    bg_path = name_map.get('menu_bg.png', os.path.join(asset_dir, imgs[0]) if imgs else None)
    play_btn = name_map.get('playbutton.png')
    title_btn = name_map.get('titlebutton.png')
    exit_btn = name_map.get('exitbutton.png')

    font_path = os.path.join(asset_dir, fonts[0]) if fonts else None
    return bg_path, play_btn, title_btn, exit_btn, font_path


class Game:
    """Handles the visual novel gameplay and dialogue display"""

    def __init__(self, screen, clock, font_names, font_dialogues, base_dir):
        self.screen = screen
        self.clock = clock
        self.font_names = font_names
        self.font_dialogues = font_dialogues
        self.base_dir = base_dir
        self.scenes = []
        self.current_scene_idx = 0
        self.current_dialogue_idx = 0
        self.background = None
        self.dialogue_frame = None
        self.back_button = None
        self.forward_button = None
        self.back_button_rect = None
        self.forward_button_rect = None
        self.settings_icon = None
        self.settings_icon_rect = None
        self.is_paused = False
        self._fade_in_start_ms = None
        self._dialogue_start_ms = None
        self._fade_overlay = pygame.Surface((WIDTH, HEIGHT))
        self._fade_overlay.fill((0, 0, 0))
        self.is_running = True
        
        # Состояния кнопок навигации
        self.back_btn_pressed = False
        self.forward_btn_pressed = False
        self.settings_btn_pressed = False
        self.btn_press_time = 0
        
        # Pause menu assets
        self.pause_assets_loaded = False
        self.pause_continue_img = None
        self.pause_exitmenu_img = None
        self.pause_exitdesktop_img = None
        self.settingsname_img = None
        self.pause_font = None
        self.pause_small_font = None
        self.volume = 0.5
        
        # Load assets
        self.load_dialogue_frame()
        self.load_navigation_buttons()
        self.load_settings_icon()
        self.load_dialogues()
        
        if self.scenes:
            self.load_scene(0)

        self._start_fade_in()

    def _start_fade_in(self):
        self._fade_in_start_ms = pygame.time.get_ticks()
    
    def load_dialogue_frame(self):
        frame_path = os.path.join(self.base_dir, 'hud_assets', 'dialogueframe.png')
        self.dialogue_frame = pygame.image.load(frame_path)
        self.dialogue_frame = pygame.transform.smoothscale(self.dialogue_frame, DIALOGUE_FRAME_SIZE).convert_alpha()
    
    def load_navigation_buttons(self):
        hud_dir = os.path.join(self.base_dir, 'hud_assets')
        self.back_button = pygame.image.load(os.path.join(hud_dir, 'backbutton.png'))
        self.back_button = pygame.transform.smoothscale(self.back_button, NAV_BUTTON_SIZE).convert_alpha()
        self.forward_button = pygame.image.load(os.path.join(hud_dir, 'forwardbutton.png'))
        self.forward_button = pygame.transform.smoothscale(self.forward_button, NAV_BUTTON_SIZE).convert_alpha()

    def load_settings_icon(self):
        hud_dir = os.path.join(self.base_dir, 'hud_assets')
        settings_path = os.path.join(hud_dir, 'settings.png')
        self.settings_icon = pygame.image.load(settings_path)
        self.settings_icon = pygame.transform.smoothscale(self.settings_icon, SETTINGS_BUTTON_SIZE).convert_alpha()
        self.settings_icon_rect = pygame.Rect(SETTINGS_BUTTON_POS, SETTINGS_BUTTON_SIZE)
    
    def load_dialogues(self):
        yaml_path = os.path.join(self.base_dir, 'dialogues.yml')
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            self.scenes = data['scenes']

    def _get_scene_background_path(self, scene):
        return scene.get('background')

    def _get_dialogue_speaker(self, dialogue):
        return dialogue.get('speaker') or dialogue.get('character') or 'Unknown'

    def _get_dialogue_text(self, dialogue):
        return dialogue.get('text', '')

    def load_scene(self, scene_idx):
        if scene_idx >= len(self.scenes):
            self.is_running = False
            return
        
        self.current_scene_idx = scene_idx
        self.current_dialogue_idx = 0
        self._dialogue_start_ms = None
        scene = self.scenes[scene_idx]
        
        bg_rel_path = self._get_scene_background_path(scene)
        if bg_rel_path:
            bg_path = os.path.join(self.base_dir, bg_rel_path)
            self.background = self.load_image(bg_path)
        else:
            self.background = None
        
        self._start_fade_in()
    
    def load_image(self, path):
        try:
            img = pygame.image.load(path)
            img = pygame.transform.smoothscale(img, (WIDTH, HEIGHT))
            return img.convert()
        except FileNotFoundError:
            return None
    
    def get_current_dialogue(self):
        if self.current_scene_idx < len(self.scenes):
            scene = self.scenes[self.current_scene_idx]
            if 'dialogues' in scene and self.current_dialogue_idx < len(scene['dialogues']):
                return scene['dialogues'][self.current_dialogue_idx]
        return None
    
    def previous_dialogue(self):
        if self.current_dialogue_idx > 0:
            self.current_dialogue_idx -= 1
            self._dialogue_start_ms = None
        elif self.current_scene_idx > 0:
            prev_scene_idx = self.current_scene_idx - 1
            self.load_scene(prev_scene_idx)
            scene = self.scenes[self.current_scene_idx]
            dialogues = scene.get('dialogues') or []
            self.current_dialogue_idx = max(0, len(dialogues) - 1)
            self._dialogue_start_ms = None
    
    def next_dialogue(self):
        if self.current_scene_idx >= len(self.scenes):
            return
        
        scene = self.scenes[self.current_scene_idx]
        if self.current_dialogue_idx < len(scene['dialogues']) - 1:
            self.current_dialogue_idx += 1
            self._dialogue_start_ms = None
        else:
            if self.current_scene_idx < len(self.scenes) - 1:
                self.load_scene(self.current_scene_idx + 1)
            else:
                self.is_running = False

    # ==================== PAUSE MENU ====================
    
    def load_pause_menu_assets(self):
        if self.pause_assets_loaded:
            return
            
        pause_dir = os.path.join(self.base_dir, 'pause_assets')
        
        # ИЗМЕНЕНО: Кнопки больше по высоте, не слишком широкие (было 720x75, стало 680x100)
        self.pause_continue_img = pygame.image.load(os.path.join(pause_dir, 'continuebutton.png'))
        self.pause_continue_img = pygame.transform.smoothscale(self.pause_continue_img, (900, 100)).convert_alpha()
        
        self.pause_exitmenu_img = pygame.image.load(os.path.join(pause_dir, 'exitmenu.png'))
        self.pause_exitmenu_img = pygame.transform.smoothscale(self.pause_exitmenu_img, (900, 100)).convert_alpha()
        
        self.pause_exitdesktop_img = pygame.image.load(os.path.join(pause_dir, 'exitdesktop.png'))
        self.pause_exitdesktop_img = pygame.transform.smoothscale(self.pause_exitdesktop_img, (900, 100)).convert_alpha()
        
        # Надпись "НАСТРОЙКИ" - не трогаем
        self.settingsname_img = pygame.image.load(os.path.join(pause_dir, 'settingsname.png'))
        self.settingsname_img = pygame.transform.smoothscale(self.settingsname_img, (650, 110)).convert_alpha()
        
        font_path = os.path.join(self.base_dir, 'game_fonts', 'Caslon Antique.ttf')
        self.pause_font = pygame.font.Font(font_path, 56)
        # ИЗМЕНЕНО: Шрифт "громкость" ещё больше (было 56, стало 64)
        self.pause_small_font = pygame.font.Font(font_path, 90)
        
        self.pause_assets_loaded = True

    def show_pause_menu(self, on_menu=None):
        """Показать меню паузы с эффектами нажатия кнопок"""
        self.load_pause_menu_assets()
        
        screen = self.screen
        clock = self.clock
        dragging = False
        
        # Сохраняем текущий кадр игры
        game_snapshot = screen.copy()
        
        # Затемнение
        dark_overlay = pygame.Surface((WIDTH, HEIGHT))
        dark_overlay.fill((0, 0, 0))
        dark_overlay.set_alpha(200)
        
        # Позиции элементов
        center_x = WIDTH // 2
        
        # ИЗМЕНЕНО: Кнопки больше по высоте, не слишком широкие (было 720x75, стало 680x100)
        btn_w, btn_h = 900, 100
        
        # Заголовок "НАСТРОЙКИ" в самом верху
        title_y = 60
        
        # Слайдер громкости (ширина 500)
        slider_w = 500
        slider_x = center_x - slider_w // 2
        slider_y = title_y + 180
        slider_h = 20
        knob_radius = 26
        
        # ИЗМЕНЕНО: Уменьшено расстояние между кнопками (было 80, стало 35)
        buttons_start_y = slider_y + 215
        button_gap = 80
        
        # Создаём кнопки с эффектами
        continue_rect = pygame.Rect(center_x - btn_w // 2, buttons_start_y, btn_w, btn_h)
        exitmenu_rect = pygame.Rect(center_x - btn_w // 2, buttons_start_y + btn_h + button_gap, btn_w, btn_h)
        exitdesktop_rect = pygame.Rect(center_x - btn_w // 2, buttons_start_y + 2 * (btn_h + button_gap), btn_w, btn_h)
        
        continue_btn = ImageButton(self.pause_continue_img, continue_rect)
        exitmenu_btn = ImageButton(self.pause_exitmenu_img, exitmenu_rect)
        exitdesktop_btn = ImageButton(self.pause_exitdesktop_img, exitdesktop_rect)
        
        buttons = [continue_btn, exitmenu_btn, exitdesktop_btn]
        
        # Для задержки после нажатия кнопки
        action_pending = None
        action_time = 0
        action_delay = 120
        
        while True:
            current_time = pygame.time.get_ticks()
            mouse_pos = pygame.mouse.get_pos()
            
            # Проверяем отложенное действие
            if action_pending and current_time - action_time > action_delay:
                if action_pending == 'exitdesktop_quit':
                    self.is_running = False
                    pygame.quit()
                    sys.exit()
                return action_pending
            
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.is_running = False
                    pygame.quit()
                    sys.exit()
                    
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    mx, my = ev.pos
                    
                    # Проверка слайдера
                    if (slider_y - knob_radius <= my <= slider_y + slider_h + knob_radius 
                        and slider_x <= mx <= slider_x + slider_w):
                        dragging = True
                        self.volume = min(1.0, max(0.0, (mx - slider_x) / slider_w))
                    
                    # Проверка кнопок
                    elif continue_btn.handle_click(ev.pos):
                        action_pending = 'continue'
                        action_time = current_time
                    elif exitmenu_btn.handle_click(ev.pos):
                        if on_menu:
                            on_menu()
                        action_pending = 'exitmenu'
                        action_time = current_time
                    elif exitdesktop_btn.handle_click(ev.pos):
                        action_pending = 'exitdesktop_quit'
                        action_time = current_time
                        
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    dragging = False
                    
                elif ev.type == pygame.MOUSEMOTION and dragging:
                    mx = ev.pos[0]
                    self.volume = min(1.0, max(0.0, (mx - slider_x) / slider_w))
                    
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        return 'continue'
            
            # Отрисовка
            screen.blit(game_snapshot, (0, 0))
            screen.blit(dark_overlay, (0, 0))
            
            # Заголовок "НАСТРОЙКИ" вверху (центрирование)
            settings_title_x = center_x - self.settingsname_img.get_width() // 2
            screen.blit(self.settingsname_img, (settings_title_x, title_y))
            
            # Слайдер громкости
            pygame.draw.rect(screen, (200, 0, 0), (slider_x, slider_y, slider_w, slider_h), border_radius=7)
            knob_x = int(slider_x + self.volume * slider_w)
            pygame.draw.circle(screen, (255, 255, 255), (knob_x, slider_y + slider_h // 2), knob_radius)
            
            # Подпись "громкость" (теперь ещё крупнее)
            vol_surf = self.pause_small_font.render("громкость", True, (255, 255, 255))
            vol_rect = vol_surf.get_rect(center=(center_x, slider_y + 75))
            screen.blit(vol_surf, vol_rect)
            
            # Кнопки с эффектами
            for btn in buttons:
                btn.draw(screen, mouse_pos)
            
            pygame.display.flip()
            clock.tick(60)

    # ==================== MAIN GAME LOOP ====================
    
    def handle_events(self, on_menu=None):
        current_time = pygame.time.get_ticks()
        
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.is_running = False
                pygame.quit()
                sys.exit()
                
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                # Проверка нажатия на иконку настроек
                if self.settings_icon_rect and self.settings_icon_rect.collidepoint(ev.pos):
                    self.settings_btn_pressed = True
                    self.btn_press_time = current_time
                
                # Навигационные кнопки
                elif self.back_button_rect and self.back_button_rect.collidepoint(ev.pos):
                    self.back_btn_pressed = True
                    self.btn_press_time = current_time
                    
                elif self.forward_button_rect and self.forward_button_rect.collidepoint(ev.pos):
                    self.forward_btn_pressed = True
                    self.btn_press_time = current_time
                    
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                # Выполняем действие при отпускании
                if self.settings_btn_pressed and self.settings_icon_rect.collidepoint(ev.pos):
                    self.settings_btn_pressed = False
                    result = self.show_pause_menu(on_menu=on_menu)
                    if result == 'exitmenu':
                        self.is_running = False
                    return
                    
                if self.back_btn_pressed and self.back_button_rect and self.back_button_rect.collidepoint(ev.pos):
                    self.previous_dialogue()
                    
                if self.forward_btn_pressed and self.forward_button_rect and self.forward_button_rect.collidepoint(ev.pos):
                    self.next_dialogue()
                
                # Сбрасываем состояния
                self.back_btn_pressed = False
                self.forward_btn_pressed = False
                self.settings_btn_pressed = False
                    
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_LEFT:
                    self.previous_dialogue()
                elif ev.key == pygame.K_RIGHT:
                    self.next_dialogue()
                elif ev.key == pygame.K_ESCAPE:
                    result = self.show_pause_menu(on_menu=on_menu)
                    if result == 'exitmenu':
                        self.is_running = False
    
    def draw_button_with_effect(self, img, rect, is_pressed, is_hover, mouse_pos):
        """Отрисовка кнопки с эффектами hover и нажатия"""
        current_time = pygame.time.get_ticks()
        
        if is_pressed:
            elapsed = current_time - self.btn_press_time
            if elapsed < 100:
                scale = BUTTON_PRESS_SCALE
                offset_y = BUTTON_PRESS_OFFSET_Y
            else:
                scale = BUTTON_HOVER_SCALE if is_hover else 1.0
                offset_y = 0
        elif is_hover:
            scale = BUTTON_HOVER_SCALE
            offset_y = 0
        else:
            scale = 1.0
            offset_y = 0
        
        new_w = max(1, int(rect.w * scale))
        new_h = max(1, int(rect.h * scale))
        scaled_img = pygame.transform.smoothscale(img, (new_w, new_h))
        
        px = rect.x + (rect.w - new_w) // 2
        py = rect.y + (rect.h - new_h) // 2 + offset_y
        
        if is_pressed:
            dark_surf = scaled_img.copy()
            dark_surf.fill((50, 50, 50), special_flags=pygame.BLEND_RGB_SUB)
            self.screen.blit(dark_surf, (px, py))
        else:
            self.screen.blit(scaled_img, (px, py))
    
    def draw(self):
        # Draw background
        if self.background:
            self.screen.blit(self.background, (0, 0))
        else:
            self.screen.fill((20, 20, 20))

        mouse_pos = pygame.mouse.get_pos()

        # Draw settings icon с эффектами
        if self.settings_icon:
            is_hover = self.settings_icon_rect.collidepoint(mouse_pos)
            self.draw_button_with_effect(
                self.settings_icon, 
                self.settings_icon_rect, 
                self.settings_btn_pressed, 
                is_hover, 
                mouse_pos
            )
        
        dialogue = self.get_current_dialogue()
        if dialogue:
            character_name = self._get_dialogue_speaker(dialogue)
            dialogue_text = self._get_dialogue_text(dialogue)
            
            # Typewriter effect
            if self._dialogue_start_ms is None:
                self._dialogue_start_ms = pygame.time.get_ticks()
            
            elapsed_ms = pygame.time.get_ticks() - self._dialogue_start_ms
            chars_to_show = int(elapsed_ms / (TYPEWRITER_SPEED * 1000))
            visible_text = dialogue_text[:chars_to_show]
            
            # Позиции элементов
            box_height = DIALOGUE_FRAME_SIZE[1]
            bottom_padding = DIALOGUE_BOTTOM_PADDING
            box_y = HEIGHT - box_height - bottom_padding

            button_size = NAV_BUTTON_SIZE[0]
            gap = NAV_BUTTON_GAP
            frame_w = self.dialogue_frame.get_width()
            total_w = button_size + gap + frame_w + gap + button_size
            start_x = (WIDTH - total_w) // 2
            forward_x = start_x
            frame_x = forward_x + button_size + gap
            back_x = frame_x + frame_w + gap

            # Dialogue frame
            if self.dialogue_frame:
                self.screen.blit(self.dialogue_frame, (frame_x, box_y))
            
            # Character name
            name_surf = self.font_names.render(character_name.upper(), True, (220, 20, 20))
            self.screen.blit(name_surf, (frame_x + DIALOGUE_FRAME_INNER_MARGIN_X, box_y + DIALOGUE_NAME_OFFSET_Y))
            
            # Dialogue text with word wrapping
            margin_x = DIALOGUE_FRAME_INNER_MARGIN_X
            margin_y = box_y + DIALOGUE_TEXT_OFFSET_Y
            max_width = frame_w - 2 * margin_x
            
            words = visible_text.split()
            lines = []
            current_line = ""
            
            for word in words:
                test_line = current_line + " " + word if current_line else word
                text_width = self.font_dialogues.size(test_line)[0]
                if text_width > max_width:
                    if current_line:
                        lines.append(current_line)
                    current_line = word
                else:
                    current_line = test_line
            
            if current_line:
                lines.append(current_line)
            
            for i, line in enumerate(lines):
                if i < 3:
                    line_surf = self.font_dialogues.render(line, True, (255, 255, 255))
                    self.screen.blit(line_surf, (frame_x + margin_x, margin_y + i * 50))
            
            # Navigation buttons с эффектами
            button_y = box_y + (box_height - NAV_BUTTON_SIZE[1]) // 2
            
            # Back button
            if self.back_button:
                self.back_button_rect = pygame.Rect(forward_x, button_y, NAV_BUTTON_SIZE[0], NAV_BUTTON_SIZE[1])
                is_hover = self.back_button_rect.collidepoint(mouse_pos)
                self.draw_button_with_effect(
                    self.back_button,
                    self.back_button_rect,
                    self.back_btn_pressed,
                    is_hover,
                    mouse_pos
                )
            
            # Forward button
            if self.forward_button:
                self.forward_button_rect = pygame.Rect(back_x, button_y, NAV_BUTTON_SIZE[0], NAV_BUTTON_SIZE[1])
                is_hover = self.forward_button_rect.collidepoint(mouse_pos)
                self.draw_button_with_effect(
                    self.forward_button,
                    self.forward_button_rect,
                    self.forward_btn_pressed,
                    is_hover,
                    mouse_pos
                )
        
        # Fade in effect
        if self._fade_in_start_ms is not None:
            elapsed = pygame.time.get_ticks() - self._fade_in_start_ms
            if elapsed >= FADE_IN_DURATION_MS:
                self._fade_in_start_ms = None
            else:
                alpha = int(255 * (1.0 - (elapsed / FADE_IN_DURATION_MS)))
                if alpha > 0:
                    self._fade_overlay.set_alpha(alpha)
                    self.screen.blit(self._fade_overlay, (0, 0))

        pygame.display.flip()
    
    def run(self, on_menu=None):
        while self.is_running:
            self.handle_events(on_menu=on_menu)
            self.draw()
            self.clock.tick(60)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Dexter - The Game')
    clock = pygame.time.Clock()

    asset_dir = find_assets_dir()
    bg_path, play_btn_path, title_btn_path, exit_btn_path, font_path = load_assets(asset_dir)

    background = pygame.image.load(bg_path).convert()
    background = pygame.transform.smoothscale(background, (WIDTH, HEIGHT))

    def load_img(path, convert_alpha=True):
        img = pygame.image.load(path)
        return img.convert_alpha() if convert_alpha else img.convert()

    play_img = load_img(play_btn_path)
    title_img = load_img(title_btn_path)
    exit_img = load_img(exit_btn_path)

    base_font = pygame.font.Font(font_path, 56)
    
    game_fonts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'game_fonts')
    font_names = pygame.font.Font(os.path.join(game_fonts_dir, 'YDKJ_The_Ride2_0.ttf'), 48)
    font_dialogues = pygame.font.Font(os.path.join(game_fonts_dir, 'Caslon Antique.ttf'), 36)

    btn_w, btn_h = 900, 220
    start_y = 360
    gap = 5

    state = {'current': 'menu', 'game': None}

    def on_play():
        state['game'] = Game(screen, clock, font_names, font_dialogues, os.path.dirname(os.path.abspath(__file__)))
        state['current'] = 'game'

    def on_menu():
        state['current'] = 'menu'

    def on_quit():
        pygame.quit()
        sys.exit()

    btn_play = Button('ИГРАТЬ', (-90, start_y, btn_w, btn_h), base_font, image=play_img, callback=on_play)
    btn_credits = Button('ТИТРЫ', (-90, start_y + (btn_h + gap), btn_w, btn_h), base_font, image=title_img, callback=None)
    btn_quit = Button('ВЫХОД', (-90, start_y + 2 * (btn_h + gap), btn_w, btn_h), base_font, image=exit_img, callback=on_quit)

    buttons = [btn_play, btn_credits, btn_quit]

    running = True
    while running:
        if state['current'] == 'menu':
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                for b in buttons:
                    b.handle_event(ev)

            if background:
                screen.blit(background, (0, 0))
            else:
                screen.fill((10, 10, 10))
            for b in buttons:
                b.draw(screen)

            pygame.display.flip()
            clock.tick(60)

        elif state['current'] == 'game':
            if state['game']:
                state['game'].run(on_menu=on_menu)
            state['current'] = 'menu'

        elif state['current'] == 'quit':
            pygame.quit()
            sys.exit()

    pygame.quit()


if __name__ == '__main__':
    main()