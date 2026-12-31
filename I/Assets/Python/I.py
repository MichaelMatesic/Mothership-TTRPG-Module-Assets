import math
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import random

from numpy.typing import NDArray
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt # pyright: ignore[reportUnknownVariableType, reportMissingTypeStubs]
from typing import cast

matplotlib.use("Agg")

# ============================================================
# OUTPUT
# ============================================================

OUTPUT_PATH = Path(__file__).resolve().parent.parent.parent / "I.png"

SEED = 28

DPI = 300

WIDTH_IN = 5.5
HEIGHT_IN = 8.5

WIDTH = int(WIDTH_IN * DPI)
HEIGHT = int(HEIGHT_IN * DPI)

# ============================================================
# LETTER
# ============================================================

FONT_PATH = "C:/Windows/Fonts/timesbd.ttf"

LETTER = "I"

LETTER_MAX_WIDTH = 1050
LETTER_MAX_HEIGHT = 1650

# ============================================================
# DOTS
# ============================================================

# 1 mm at 300 DPI = approximately 11.81 pixels.
DOT_DIAMETER_PX = DPI / 25.4

# Regular spacing between grid points.
GRID_SPACING = 16.0

# Maximum displacement for completely uninfected points.
MAX_POSITION_SCATTER = GRID_SPACING / 2.0

# ============================================================
# INFECTION
# ============================================================

RADIAL_INFECTION_DISTANCE = 75.0

# ============================================================
# GAUSSIAN CLUSTERS
# ============================================================

NUM_CLUSTERS = 30

CLUSTER_SPREAD_MIN = 35
CLUSTER_SPREAD_MAX = 90

CLUSTER_STRENGTH_MIN = 0.90
CLUSTER_STRENGTH_MAX = 1.0

CLUSTER_CLEARANCE_SIGMAS = 4.0
CLUSTER_POSITION_ATTEMPTS = 100000

# ============================================================
# COLOURS
# ============================================================

RGB = tuple[int, int, int]
Point = tuple[float, float]

BACKGROUND_COLOR: RGB = (128, 128, 128)
POPULATION_COLOR: RGB = (255, 255, 255)
LETTER_COLOR: RGB = (0, 0, 0)
MARKER_COLOR: RGB = (255, 0, 0)

# ============================================================
# COLOUR FUNCTIONS
# ============================================================

def to_mpl_color(
    color: RGB,
) -> tuple[float, float, float]:
    """Convert an RGB colour from 0-255 to Matplotlib's 0-1 range."""

    return (color[0] / 255.0, color[1] / 255.0, color[2] / 255.0)

def infection_color(strength: float) -> RGB:
    """Interpolate between white and black."""

    strength = max(0.0, min(1.0, strength))

    return tuple(
        int(
            POPULATION_COLOR[channel] * (1.0 - strength)
            + LETTER_COLOR[channel] * strength
        )
        for channel in range(3)
    )  # type: ignore[return-value]

# ============================================================
# LETTER MASK
# ============================================================

def create_letter_mask() -> NDArray[np.bool_]:

    if not Path(FONT_PATH).is_file():
        raise FileNotFoundError(
            f"Times New Roman Bold font not found: {FONT_PATH}"
        )

    font_size = 1800
    font = ImageFont.truetype(FONT_PATH, font_size)

    bbox = font.getbbox(LETTER)

    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    scale = min(
        LETTER_MAX_WIDTH / text_width,
        LETTER_MAX_HEIGHT / text_height,
    )

    font_size = int(font_size * scale)
    font = ImageFont.truetype(FONT_PATH, font_size)

    bbox = font.getbbox(LETTER)

    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    center_x = WIDTH // 2
    center_y = HEIGHT // 2

    x = center_x - text_width // 2 - bbox[0]
    y = center_y - text_height // 2 - bbox[1]

    mask_image = Image.new("L", (WIDTH, HEIGHT), 0)
    draw = ImageDraw.Draw(mask_image)

    draw.text(
        (round(x), round(y)),
        LETTER,
        font=font,
        fill=255,
    )

    mask = np.array(mask_image) > 0

    # Enforce exact symmetry around the central pixel.
    top_left = mask[:HEIGHT // 2 + 1, :WIDTH // 2 + 1]

    mask[:HEIGHT // 2 + 1, :WIDTH // 2 + 1] = top_left
    mask[:HEIGHT // 2 + 1, WIDTH // 2:] = np.fliplr(
        top_left
    )[:, 1:]
    mask[HEIGHT // 2:, :WIDTH // 2 + 1] = np.flipud(
        top_left
    )[1:, :]
    mask[HEIGHT // 2:, WIDTH // 2:] = np.flipud(
        np.fliplr(top_left)
    )[1:, 1:]

    return mask

# ============================================================
# POPULATION GENERATION
# ============================================================

def generate_population() -> list[Point]:
    """Generate an odd-sized grid centered exactly on the canvas."""

    points: list[Point] = []

    center_x = WIDTH // 2
    center_y = HEIGHT // 2

    half_columns = round(center_x / GRID_SPACING)
    half_rows = round(center_y / GRID_SPACING)

    for row in range(-half_rows, half_rows + 1):

        y = center_y + row * GRID_SPACING

        for column in range(-half_columns, half_columns + 1):

            x = center_x + column * GRID_SPACING

            points.append((float(x), float(y)))

    return points

# ============================================================
# GAUSSIAN CLUSTERS
# ============================================================

def generate_clusters(
    distance_map: NDArray[np.float64],
) -> list[dict[str, float]]:

    clusters: list[dict[str, float]] = []

    for _ in range(NUM_CLUSTERS):

        spread = random.uniform(
            CLUSTER_SPREAD_MIN,
            CLUSTER_SPREAD_MAX,
        )

        strength = random.uniform(
            CLUSTER_STRENGTH_MIN,
            CLUSTER_STRENGTH_MAX,
        )

        minimum_distance = (
            RADIAL_INFECTION_DISTANCE
            + CLUSTER_CLEARANCE_SIGMAS * spread
        )

        for _ in range(CLUSTER_POSITION_ATTEMPTS):

            x = random.uniform(0, WIDTH)
            y = random.uniform(0, HEIGHT)

            pixel_x = min(WIDTH - 1, max(0, int(x)))
            pixel_y = min(HEIGHT - 1, max(0, int(y)))

            if distance_map[pixel_y, pixel_x] >= minimum_distance:

                clusters.append({
                    "x": x,
                    "y": y,
                    "spread": spread,
                    "strength": strength,
                })

                break

        else:
            raise RuntimeError(
                f"Could not position cluster "
                f"{len(clusters) + 1}/{NUM_CLUSTERS}. "
                "Try reducing CLUSTER_SPREAD_MAX or "
                "CLUSTER_CLEARANCE_SIGMAS."
            )

    return clusters

def evaluate_cluster_infection(
    x: float,
    y: float,
    clusters: list[dict[str, float]],
) -> float:
    """Sum Gaussian cluster contributions, capped at full infection."""

    total_strength = 0.0

    for cluster in clusters:

        dx = x - cluster["x"]
        dy = y - cluster["y"]
        spread = cluster["spread"]

        gaussian = math.exp(
            -(dx * dx + dy * dy) / (2 * spread * spread)
        )

        total_strength += gaussian * cluster["strength"]

    return min(1.0, total_strength)

# ============================================================
# POSITIONAL SCATTER
# ============================================================

def scatter_position(
    x: float,
    y: float,
    infection_strength: float,
) -> Point:
    """Displace points in proportion to their lack of infection."""

    infection_strength = max(
        0.0,
        min(1.0, infection_strength),
    )

    scatter_distance = (
        MAX_POSITION_SCATTER * (1.0 - infection_strength)
    )

    if scatter_distance <= 0:
        return x, y

    angle = random.uniform(0, math.tau)
    distance = scatter_distance * math.sqrt(random.random())

    scattered_x = x + math.cos(angle) * distance
    scattered_y = y + math.sin(angle) * distance

    return scattered_x, scattered_y

# ============================================================
# COLLISION DETECTION
# ============================================================

def resolve_collisions(
    population: list[Point],
    colors: list[RGB],
    infection_strengths: list[float],
    protected_indices: set[int],
) -> tuple[list[Point], list[RGB]]:
    """
    Scatter points according to infection strength, then remove
    points that collide with already accepted points.

    Protected markers are processed first and cannot be removed.
    Other points are prioritized by infection strength.
    """

    minimum_distance = DOT_DIAMETER_PX
    minimum_distance_squared = minimum_distance ** 2

    # --------------------------------------------------------
    # 1. SCATTER POINTS
    # --------------------------------------------------------

    scattered_population = [
        (x, y) if index in protected_indices
        else scatter_position(x, y, strength)
        for index, ((x, y), strength) in enumerate(
            zip(population, infection_strengths)
        )
    ]

    # --------------------------------------------------------
    # 2. PRIORITIZE PROTECTED AND INFECTED POINTS
    # --------------------------------------------------------

    tie_breakers = [
        random.random()
        for _ in range(len(population))
    ]

    processing_order = sorted(
        range(len(population)),
        key=lambda index: (
            index not in protected_indices,
            -infection_strengths[index],
            tie_breakers[index],
        ),
    )

    # --------------------------------------------------------
    # 3. CHECK COLLISIONS USING A SPATIAL HASH
    # --------------------------------------------------------

    cell_size = minimum_distance

    spatial_grid: dict[tuple[int, int], list[int]] = {}

    retained_points: list[Point] = []
    retained_colors: list[RGB] = []

    for index in processing_order:

        x, y = scattered_population[index]

        cell_x = math.floor(x / cell_size)
        cell_y = math.floor(y / cell_size)

        collision = False

        for offset_y in (-1, 0, 1):

            for offset_x in (-1, 0, 1):

                neighboring_cell = (
                    cell_x + offset_x,
                    cell_y + offset_y,
                )

                for retained_index in spatial_grid.get(
                    neighboring_cell,
                    [],
                ):

                    retained_x, retained_y = scattered_population[
                        retained_index
                    ]

                    dx = x - retained_x
                    dy = y - retained_y

                    if (
                        dx * dx + dy * dy
                        < minimum_distance_squared
                    ):
                        collision = True
                        break

                if collision:
                    break

            if collision:
                break

        # Protected markers are accepted even if they collide
        # with another protected marker.
        if collision and index not in protected_indices:
            continue

        spatial_grid.setdefault(
            (cell_x, cell_y),
            [],
        ).append(index)

        retained_points.append(scattered_population[index])
        retained_colors.append(colors[index])

    return retained_points, retained_colors

# ============================================================
# RENDERING
# ============================================================

def render_population(
    population: list[Point],
    colors: list[RGB],
    output_path: Path,
) -> None:

    diameter_points = DOT_DIAMETER_PX * 72.0 / DPI
    marker_area = math.pi * (diameter_points / 2.0) ** 2

    background_mpl = to_mpl_color(BACKGROUND_COLOR)

    fig = plt.figure( # pyright: ignore[reportUnknownMemberType]
        figsize=(WIDTH_IN, HEIGHT_IN),
        dpi=DPI,
        facecolor=background_mpl,
    )

    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0)) # pyright: ignore[reportUnknownMemberType]

    ax.set_xlim(0, WIDTH)
    ax.set_ylim(HEIGHT, 0)
    ax.set_aspect("equal")
    ax.set_facecolor(background_mpl)
    ax.axis("off")

    color_groups: dict[RGB, list[Point]] = {}

    for point, color in zip(population, colors):
        color_groups.setdefault(color, []).append(point)

    for color, points in color_groups.items():

        coordinates = np.asarray(points, dtype=np.float64)

        ax.scatter( # pyright: ignore[reportUnknownMemberType]
            coordinates[:, 0],
            coordinates[:, 1],
            s=marker_area,
            marker="o",
            c=[to_mpl_color(color)],
            linewidths=0,
            edgecolors="none",
        )

    fig.savefig( # pyright: ignore[reportUnknownMemberType]
        output_path,
        dpi=DPI,
        facecolor=background_mpl,
        edgecolor=background_mpl,
        pad_inches=0,
    )

    plt.close(fig)

# ============================================================
# SEED GENERATION
# ============================================================

def generate_seed(
    seed: int,
    letter_mask: NDArray[np.bool_],
    distance_map: NDArray[np.float64],
) -> tuple[int, int, int]:

    random.seed(seed)
    np.random.seed(seed)

    # --------------------------------------------------------
    # 1. CREATE COMPLETE GRID
    # --------------------------------------------------------

    candidate_points = generate_population()

    center_x = WIDTH // 2
    center_y = HEIGHT // 2

    center_point = (float(center_x), float(center_y))
    center_index = candidate_points.index(center_point)

    # --------------------------------------------------------
    # 2. LOCATE THE UPPER RED MARKER
    # --------------------------------------------------------

    top_of_letter = int(np.where(letter_mask)[0].min())

    target_y = top_of_letter / 2.0

    # Snap to the nearest existing grid row.
    upper_marker_y = (
        center_y
        + round((target_y - center_y) / GRID_SPACING) * GRID_SPACING
    )

    upper_marker_index = candidate_points.index(
        (float(center_x), float(upper_marker_y))
    )

    protected_indices = {
        center_index,
        upper_marker_index,
    }

    # --------------------------------------------------------
    # 3. APPLY LETTER MASK AND RADIAL GRADIENT
    # --------------------------------------------------------

    colors: list[RGB] = []
    infection_strengths: list[float] = []

    for x, y in candidate_points:

        pixel_x = min(WIDTH - 1, max(0, int(x)))
        pixel_y = min(HEIGHT - 1, max(0, int(y)))

        if letter_mask[pixel_y, pixel_x]:

            colors.append(LETTER_COLOR)
            infection_strengths.append(1.0)

        else:

            distance = distance_map[pixel_y, pixel_x]

            radial_strength = max(
                0.0,
                1.0 - distance / RADIAL_INFECTION_DISTANCE,
            )

            colors.append(infection_color(radial_strength))
            infection_strengths.append(radial_strength)

    # --------------------------------------------------------
    # 4. GENERATE AND APPLY CLUSTERS
    # --------------------------------------------------------

    clusters = generate_clusters(distance_map)

    for index, (x, y) in enumerate(candidate_points):

        pixel_x = min(WIDTH - 1, max(0, int(x)))
        pixel_y = min(HEIGHT - 1, max(0, int(y)))

        # Preserve the solid black letter.
        if letter_mask[pixel_y, pixel_x]:
            continue

        cluster_strength = evaluate_cluster_infection(
            x,
            y,
            clusters,
        )

        total_strength = min(
            1.0,
            infection_strengths[index] + cluster_strength,
        )

        infection_strengths[index] = total_strength
        colors[index] = infection_color(total_strength)

    # --------------------------------------------------------
    # 5. APPLY THE RED MARKER COLOURS
    # --------------------------------------------------------

    colors[center_index] = MARKER_COLOR
    infection_strengths[center_index] = 1.0

    colors[upper_marker_index] = MARKER_COLOR
    infection_strengths[upper_marker_index] = 1.0

    # --------------------------------------------------------
    # 6. SCATTER POINTS AND RESOLVE COLLISIONS
    # --------------------------------------------------------

    candidate_points, colors = resolve_collisions(
        candidate_points,
        colors,
        infection_strengths,
        protected_indices,
    )

    # --------------------------------------------------------
    # 7. RENDER RETAINED POINTS
    # --------------------------------------------------------

    render_population(
        candidate_points,
        colors,
        OUTPUT_PATH,
    )

    return (
        len(infection_strengths),
        len(candidate_points),
        len(infection_strengths) - len(candidate_points),
    )

# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print(f"Generating seed {SEED}...")
    print(f"Resolution: {WIDTH} x {HEIGHT} px at {DPI} DPI")
    print(f"Dot diameter: {DOT_DIAMETER_PX:.2f} px (1 mm)")
    print(f"Grid spacing: {GRID_SPACING:.1f} px")
    print(f"Maximum positional scatter: {MAX_POSITION_SCATTER:.1f} px")
    print(f"Minimum point separation: {DOT_DIAMETER_PX:.2f} px")
    print(f"Background: {BACKGROUND_COLOR}")
    print(f"Output: {OUTPUT_PATH}")
    print()

    # Create the letter mask and its distance map once.
    letter_mask = create_letter_mask()
    distance_map = cast(
        NDArray[np.float64],
        distance_transform_edt(~letter_mask),
    )

    candidate_count, retained_count, removed_count = generate_seed(
        SEED,
        letter_mask,
        distance_map,
    )

    print()
    print("=" * 60)
    print(f"Seed {SEED} completed.")
    print(f"Grid points: {candidate_count:,}")
    print(f"Retained points: {retained_count:,}")
    print(f"Removed by collisions: {removed_count:,}")
    print(f"Output: {OUTPUT_PATH}")
    print("=" * 60)

if __name__ == "__main__":
    main()