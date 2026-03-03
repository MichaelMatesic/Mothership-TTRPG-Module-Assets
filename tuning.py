import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button, TextBox
from matplotlib.animation import FuncAnimation
from matplotlib.ticker import MultipleLocator

# Set up the figure with blue/purple/white theme
plt.style.use('dark_background')
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
fig.patch.set_facecolor('#4d3f71')  # Purple border/edge background

# Set background color for all axes
for ax in [ax1, ax2, ax3]:
    ax.set_facecolor('#ab97dc')  # Bright blue plot area

# Adjust layout to make room for sliders and controls
plt.subplots_adjust(left=0.1, bottom=0.3, right=0.95, top=0.93, hspace=0.18)

# Countdown duration and resolution
max_min = 10  # total countdown duration in minutes
initial_max_min = max_min  # store initial value for fixed x-axis
step_sec = 0.1  # sample/refresh interval in seconds
interval_ms = int(step_sec * 1000)  # timer interval in ms
total_frames = int(max_min * 60 / step_sec)  # number of frames to span max_min minutes

# X range: countdown from max_min to 0 at 0.1s resolution
x_full = np.linspace(max_min, 0, total_frames)
x_current = np.array([])  # Start with empty data

# Initialize line objects for each panel
line1, = ax1.plot([], [], 'w-', linewidth=2, alpha=0.9)
line2, = ax2.plot([], [], 'w-', linewidth=2, alpha=0.9)
line3, = ax3.plot([], [], 'w-', linewidth=2, alpha=0.9)

# Set up the plots
for ax in [ax1, ax2, ax3]:
    ax.set_xlim(initial_max_min, 0)  # Reversed x-axis for countdown - fixed scale
    ax.set_ylim(-6, 6)
    ax.grid(True, alpha=0.3, color='white')
    ax.tick_params(colors='white', pad=12)  # extra pad to avoid label shift
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.xaxis.set_major_locator(MultipleLocator(1))

# Labels and titles
ax1.set_ylabel('Target', color='white', fontsize=12, fontweight='bold')
ax2.set_ylabel('Injection', color='white', fontsize=12, fontweight='bold')
ax3.set_ylabel('Residual', color='white', fontsize=12, fontweight='bold')

# Anchor y-labels so they do not shift with tick width
ax1.yaxis.set_label_coords(-0.05, 0.5)
ax2.yaxis.set_label_coords(-0.05, 0.5)
ax3.yaxis.set_label_coords(-0.05, 0.5)
ax3.set_xlabel('Time (minutes)', color='white', fontsize=12, fontweight='bold', labelpad=12)

fig.suptitle('Field Stabilization Protocol', color='white', fontsize=14, fontweight='bold', y=0.97)
# Full-screen overlay for status messages
overlay_ax = fig.add_axes([0, 0, 1, 1], facecolor='none')
overlay_ax.set_axis_off()
overlay_text = overlay_ax.text(
    0.5,
    0.5,
    '',
    ha='center',
    va='center',
    fontsize=28,
    fontweight='bold',
    color='white',
    transform=overlay_ax.transAxes,
    wrap=True,
)
overlay_text.set_visible(False)

# Function definitions
def y1_func(x):
    """Reference function: y1 = -4sin(πx/10)sin(10π/x)"""
    # Avoid division by zero
    with np.errstate(divide='ignore', invalid='ignore'):
        result = -4 * np.sin(np.pi * x / 10) * np.sin(10 * np.pi / x)
        result = np.nan_to_num(result, nan=0.0, posinf=0.0, neginf=0.0)
    return result

def y2_func(x, a, b, c):
    """Adjustable function: y2 = a·sin(πx/b)sin(cπx)"""
    with np.errstate(divide='ignore', invalid='ignore'):
        result = a * np.sin(np.pi * x / b) * np.sin(c * np.pi / x)
        result = np.nan_to_num(result, nan=0.0, posinf=0.0, neginf=0.0)
    return result

# Create slider axes
ax_a = plt.axes([0.15, 0.17, 0.7, 0.02], facecolor='#4d3f71')
ax_b = plt.axes([0.15, 0.13, 0.7, 0.02], facecolor='#4d3f71')
ax_c = plt.axes([0.15, 0.09, 0.7, 0.02], facecolor='#4d3f71')
    
# Create sliders
slider_a = Slider(ax_a, 'a', -20, 20, valinit=np.random.uniform(-20, 20), valstep=0.1, color='white', initcolor='none')
slider_b = Slider(ax_b, 'b', -20, 20, valinit=np.random.uniform(-20, 20), valstep=0.1, color='white', initcolor='none')
slider_c = Slider(ax_c, 'c', -20, 20, valinit=np.random.uniform(-20, 20), valstep=0.1, color='white', initcolor='none')

# Style slider labels
for slider in [slider_a, slider_b, slider_c]:
    slider.label.set_color('white')
    slider.valtext.set_color('white')

# Create control buttons and time input
ax_time = plt.axes([0.15, 0.04, 0.08, 0.03], facecolor='#4d3f71')
ax_playpause = plt.axes([0.26, 0.04, 0.10, 0.03], facecolor='#4d3f71')
ax_restart = plt.axes([0.38, 0.04, 0.10, 0.03], facecolor='#4d3f71')
ax_submit = plt.axes([0.50, 0.04, 0.12, 0.03], facecolor='#4d3f71')

# Create widgets
time_box = TextBox(ax_time, 'Time (M:S): ', initial=f'{int(max_min)}:00', color='#4d3f71', hovercolor='#6d5f91', label_pad=0.01)
time_box.label.set_color('white')
time_box.text_disp.set_color('white')
# Add visible border to textbox
for spine in ax_time.spines.values():
    spine.set_edgecolor('white')
    spine.set_linewidth(1.2)

btn_playpause = Button(ax_playpause, 'Pause', color='#4d3f71', hovercolor='#6d5f91')
btn_restart = Button(ax_restart, 'Restart', color='#4d3f71', hovercolor='#6d5f91')
btn_submit = Button(ax_submit, 'Submit', color='#4d3f71', hovercolor='#6d5f91')

# Style button labels
for btn in [btn_playpause, btn_restart, btn_submit]:
    btn.label.set_color('white')

# Animation control state
is_paused = False
overlay_timer = None  # hides transient messages
flash_timer = None    # flashes overlay visibility

# Animation state
current_index = 0
max_index = len(x_full)

def update_time(text):
    """Prefill data up to the entered time (format M:S or MM:SS) without changing total duration"""
    global current_index, x_current
    try:
        parts = text.split(':')
        if len(parts) == 2:
            minutes = int(parts[0])
            seconds = int(parts[1])
            target_time = minutes + seconds / 60.0
            # Clamp to valid range
            target_time = max(0.0, min(initial_max_min, target_time))

            # Determine how many frames correspond to the range [initial_max_min -> target_time]
            # x_full is descending; take count of values >= target_time
            idx = int(np.sum(x_full >= target_time))
            idx = max(0, min(idx, max_index))

            current_index = idx
            x_current = x_full[:current_index]

            # Update lines immediately with current slider values
            if current_index > 0:
                a = slider_a.val
                b = slider_b.val
                c = slider_c.val
                y1 = y1_func(x_current)
                y2 = y2_func(x_current, a, b, c)
                y_sum = y1 + y2
                line1.set_data(x_current, y1)
                line2.set_data(x_current, y2)
                line3.set_data(x_current, y_sum)

                # Auto-scale all axes with minimum bounds of +/-5 and at least +/-1 buffer
                def _autoscale(ax, data):
                    if len(data) == 0:
                        return
                    ymin, ymax = np.min(data), np.max(data)
                    span = ymax - ymin
                    pad = max(1.0, 0.1 * span)  # always keep at least +/-1 buffer
                    new_min = ymin - pad
                    new_max = ymax + pad
                    # enforce at least [-5, 5]
                    new_min = min(new_min, -5)
                    new_max = max(new_max, 5)
                    ax.set_ylim(new_min, new_max)

                _autoscale(ax1, y1)
                _autoscale(ax2, y2)
                _autoscale(ax3, y_sum)

            fig.canvas.draw_idle()
    except:
        pass  # Ignore invalid input

def toggle_playpause(event):
    """Toggle between play and pause"""
    global is_paused
    if is_paused:
        # Currently paused, so play
        is_paused = False
        btn_playpause.label.set_text('Pause')
        clear_overlay()
        anim.resume()
    else:
        # Currently playing, so pause
        is_paused = True
        btn_playpause.label.set_text('Play')
        anim.pause()
    fig.canvas.draw_idle()

def restart_animation(event):
    """Restart animation from beginning"""
    global current_index, x_current, is_paused, overlay_timer, flash_timer, max_min, x_full, max_index
    if overlay_timer is not None:
        overlay_timer.stop()
        overlay_timer = None
    if flash_timer is not None:
        flash_timer.stop()
        flash_timer = None
    # Reset duration to original initial_max_min
    max_min = initial_max_min
    total_frames = int(max_min * 60 / step_sec)
    x_full = np.linspace(max_min, 0, total_frames)
    max_index = len(x_full)

    current_index = 0
    x_current = np.array([])
    is_paused = False
    btn_playpause.label.set_text('Pause')  # ensure button text matches running state
    overlay_text.set_visible(False)

    # Reset time box display to original max_min
    minutes = int(initial_max_min)
    seconds = int(round((initial_max_min - minutes) * 60))
    if seconds == 60:
        minutes += 1
        seconds = 0
    time_box.set_val(f"{minutes:02d}:{seconds:02d}")
    
    # Reinitialize sliders with fresh random values
    slider_a.set_val(np.random.uniform(-20, 20))
    slider_b.set_val(np.random.uniform(-20, 20))
    slider_c.set_val(np.random.uniform(-20, 20))
    
    # Clear plot data
    line1.set_data([], [])
    line2.set_data([], [])
    line3.set_data([], [])
    
    # Resume if paused
    anim.resume()
    fig.canvas.draw_idle()

def clear_overlay():
    """Hide overlay and clear transient timers"""
    global overlay_timer, flash_timer
    overlay_text.set_visible(False)
    if overlay_timer is not None:
        overlay_timer.stop()
        overlay_timer = None
    if flash_timer is not None:
        flash_timer.stop()
        flash_timer = None
    fig.canvas.draw_idle()


def show_overlay(message, color, pause):
    """Show full-screen message, optionally pausing animation"""
    global is_paused, flash_timer
    overlay_text.set_text(message)
    overlay_text.set_color(color)
    overlay_text.set_bbox(dict(facecolor='black', alpha=0.75, edgecolor=color, boxstyle='round,pad=0.6'))
    overlay_text.set_visible(True)

    # Start flashing at 1 Hz
    if flash_timer is not None:
        flash_timer.stop()
    flash_timer = fig.canvas.new_timer(interval=1000)
    def _flash():
        overlay_text.set_visible(not overlay_text.get_visible())
        fig.canvas.draw_idle()
    flash_timer.add_callback(_flash)
    flash_timer.start()

    if pause:
        is_paused = True
        btn_playpause.label.set_text('Play')
        anim.pause()
    fig.canvas.draw_idle()


def submit(event):
    """Validate slider values and show status"""
    global overlay_timer, is_paused, max_min, x_full, max_index, current_index, flash_timer
    a = slider_a.val
    b = slider_b.val
    c = slider_c.val

    # Stop any existing transient timer
    if overlay_timer is not None:
        overlay_timer.stop()
        overlay_timer = None
    if flash_timer is not None:
        flash_timer.stop()
        flash_timer = None

    if np.isclose(a, 4.0) and np.isclose(b, 10.0) and np.isclose(c, 10.0):
        # Success: pause and hold overlay
        show_overlay('Success: Field Stabilized', '#00ff7f', pause=True)
    elif np.isclose(a, 4.0) and np.isclose(b, 0.1) and np.isclose(c, 10.0):
        # Critical error: pause and hold overlay
        show_overlay('Critical Error: Field Overload Detected', '#ff4d4d', pause=True)
    else:
        # Transient error: show for 5 seconds, do not pause
        show_overlay('Error: Field not Stabalized', '#ff4d4d', pause=False)
        overlay_timer = fig.canvas.new_timer(interval=5000)
        overlay_timer.add_callback(clear_overlay)
        overlay_timer.start()

# Connect widgets to functions
time_box.on_submit(update_time)
btn_playpause.on_clicked(toggle_playpause)
btn_restart.on_clicked(restart_animation)
btn_submit.on_clicked(submit)

def update_plot(val=None):
    """Update the plot when sliders change"""
    a = slider_a.val
    b = slider_b.val
    c = slider_c.val
    
    if len(x_current) > 0:
        # Update y values for current x range
        y1 = y1_func(x_current)
        y2 = y2_func(x_current, a, b, c)
        y_sum = y1 + y2
        
        line1.set_data(x_current, y1)
        line2.set_data(x_current, y2)
        line3.set_data(x_current, y_sum)

        # Auto-scale all axes with minimum bounds of +/-5 and at least +/-1 buffer
        def _autoscale(ax, data):
            if len(data) == 0:
                return
            ymin, ymax = np.min(data), np.max(data)
            span = ymax - ymin
            pad = max(1.0, 0.1 * span)  # always keep at least +/-1 buffer
            new_min = ymin - pad
            new_max = ymax + pad
            # enforce at least [-5, 5]
            new_min = min(new_min, -5)
            new_max = max(new_max, 5)
            ax.set_ylim(new_min, new_max)

        _autoscale(ax1, y1)
        _autoscale(ax2, y2)
        _autoscale(ax3, y_sum)
    
    fig.canvas.draw_idle()

# Connect sliders to update function
slider_a.on_changed(update_plot)
slider_b.on_changed(update_plot)
slider_c.on_changed(update_plot)

def animate(frame):
    """Animation function: adds one step (~0.1s) of data each frame"""
    global current_index, x_current, x_full, max_index, max_min
    
    # Skip if paused
    if is_paused:
        return line1, line2, line3
    
    # Each update adds one step worth of data
    if current_index < max_index:
        current_index += 1
        x_current = x_full[:current_index]
        
        # Get current slider values
        a = slider_a.val
        b = slider_b.val
        c = slider_c.val
        
        # Calculate y values
        y1 = y1_func(x_current)
        y2 = y2_func(x_current, a, b, c)
        y_sum = y1 + y2
        
        # Update line data
        line1.set_data(x_current, y1)
        line2.set_data(x_current, y2)
        line3.set_data(x_current, y_sum)

        # Auto-scale all axes with minimum bounds of +/-5 and at least +/-1 buffer
        def _autoscale(ax, data):
            if len(data) == 0:
                return
            ymin, ymax = np.min(data), np.max(data)
            span = ymax - ymin
            pad = max(1.0, 0.1 * span)  # always keep at least +/-1 buffer
            new_min = ymin - pad
            new_max = ymax + pad
            # enforce at least [-5, 5]
            new_min = min(new_min, -5)
            new_max = max(new_max, 5)
            ax.set_ylim(new_min, new_max)

        _autoscale(ax1, y1)
        _autoscale(ax2, y2)
        _autoscale(ax3, y_sum)
    else:
        # Reset animation with new random slider values
        # Always reset to initial max_min
        max_min = initial_max_min
        total_frames = int(max_min * 60 / step_sec)
        x_full = np.linspace(max_min, 0, total_frames)
        max_index = len(x_full)
        
        current_index = 0
        x_current = np.array([])
        
        # Update textbox to show reset time
        time_box.set_val(f'{int(max_min)}:00')
        
        # Set new random values for sliders
        slider_a.set_val(np.random.uniform(-20, 20))
        slider_b.set_val(np.random.uniform(-20, 20))
        slider_c.set_val(np.random.uniform(-20, 20))
    
    return line1, line2, line3

# Create animation (updates every interval_ms; finishes in max_min minutes)
anim = FuncAnimation(
    fig,
    animate,
    frames=max_index,
    interval=interval_ms,
    blit=False,  # keep sliders responsive
    repeat=True,  # restart after each cycle
    cache_frame_data=False,
)

# Show the plot
plt.show()
