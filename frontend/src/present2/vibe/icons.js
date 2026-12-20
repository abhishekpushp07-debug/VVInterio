import {
  Archive, Armchair, Bath, Bed, BookOpen, ChefHat, Circle, Clock, DoorClosed, Flame, Flower2, Frame, Gem, Grid3x3, Lamp, LampCeiling, LampDesk, LampFloor,
  Layers, Lightbulb, PaintRoller, ShowerHead, Sofa, Sparkles, Sprout, Square, Tv, UtensilsCrossed, Blinds, Wallpaper,
} from "lucide-react";

// VB1 — the category's line icon (named tiles): one calm line icon per LIB1 category, a group icon otherwise.
const BY_CAT = {
  sofa: Sofa, lounge_chair: Armchair, swing: Armchair, chair: Armchair, dining_chair: Armchair, ottoman: Circle, bench: Square,
  coffee_table: Square, side_table: Circle, tv_unit: Tv, dining_table: UtensilsCrossed, bed: Bed, bedside_table: Archive, wardrobe: DoorClosed,
  dresser: Archive, study_table: LampDesk, bookshelf: BookOpen, storage: Archive, bar_unit: Archive, puja_unit: Flame, shoe_rack: Archive,
  pendant: LampCeiling, chandelier: LampCeiling, floor_lamp: LampFloor, table_lamp: Lamp, wall_sconce: Lightbulb, ceiling_light: Lightbulb,
  rug: Layers, curtains: Blinds, cushions: Square, bedding: Bed, throws: Layers,
  wall_art: Frame, mirror: Circle, vases: Flower2, wall_plates: Circle, baskets: Archive, planters: Sprout, clocks: Clock, sculptures: Gem,
  candles: Flame, frames: Frame, wall_hangings: Frame,
  wallpaper: Wallpaper, paint: PaintRoller, panelling: Grid3x3, flooring: Grid3x3, tiles: Grid3x3, false_ceiling: Grid3x3,
  kitchen_cabinets: ChefHat, countertop: ChefHat, vanity: Bath, bath_fittings: ShowerHead,
};

export const catIcon = (category) => BY_CAT[category] || Sparkles;
