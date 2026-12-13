#!/bin/bash

# Configuration
preferred_players=(
    plasma-browser-integration
    firefox
    strawberry
)

ignored_players="kdeconnect"

# Get all local media players, excluding ignored players.
mapfile -t players < <(
    playerctl --ignore-player="$ignored_players" -l 2>/dev/null
)

# Check if any player is currently playing.
any_playing=false

for player in "${players[@]}"; do
    status=$(playerctl -p "$player" status 2>/dev/null)
    
    if [[ "$status" == "Playing" ]]; then
        any_playing=true
        break
    fi
done

if [[ "$any_playing" == true ]]; then
    
    # Pause all playing local players.
    for player in "${players[@]}"; do
        if [[ "$(playerctl -p "$player" status 2>/dev/null)" == "Playing" ]]; then
            playerctl -p "$player" pause && echo "Paused $player"
        fi
    done
    
else
    
    # Resume players in priority order.
    for preferred in "${preferred_players[@]}"; do
        for player in "${players[@]}"; do
            if [[ "$player" == "$preferred"* ]]; then
                if [[ "$(playerctl -p "$player" status 2>/dev/null)" == "Paused" ]]; then
                    if playerctl -p "$player" play; then
                        echo "Resumed $player"
                        exit 0
                    fi
                fi
            fi
        done
    done
    
    # Resume any other paused local player.
    for player in "${players[@]}"; do
        if [[ "$(playerctl -p "$player" status 2>/dev/null)" == "Paused" ]]; then
            if playerctl -p "$player" play; then
                echo "Resumed $player"
                exit 0
            fi
        fi
    done
    
fi
