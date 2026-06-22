# Pit Game

Pit Game is a small machine learning powered arcade prototype built with `Pygame`, `PyTorch`, and `scikit-learn`.

You control a runner moving across a grassy arena while hidden pits suddenly appear based on a prediction of where you are likely to move next. The challenge is simple to understand and surprisingly tense to play. Stay alert, dodge the pit, and avoid becoming another fall on the counter.


![Pit Game gameplay screenshot](docs/pit-gameplay.png)

## What is in this project

This project is a `Pygame` based game where the player moves around the ground and tries to avoid pits that appear suddenly. The pit placement is connected to a small machine learning model that predicts where the player is likely to move.

### Main game files

- `game.py` contains the main playable version of the game
- `DataCollector.py` records player position and velocity during gameplay
- `model.py` defines the neural network used for movement prediction
- `train.py` trains the model using saved gameplay data
- `model_eval.py` loads the trained model and runs prediction during the game

### Data and model files

- `dataset.pkl` stores the training data collected from gameplay
- `movement_predictor.pth` stores the trained model weights

## How it works

The game keeps track of the player's recent movement. After enough frames are collected, the model predicts the player's future movement offset. The game then uses that prediction to spawn a pit near the expected future position.

Basic flow:

1. Move the player around the map
2. The game records recent movement data
3. The model predicts where the player may go next
4. A pit appears near that predicted position
5. The player must dodge the pit and avoid falling

When the game window is closed, collected gameplay data is saved into `dataset.pkl`. That data can then be used to retrain the model.

## Tech stack

- `Python`
- `Pygame`
- `PyTorch`
- `scikit-learn`

## Getting started

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv myvenv
.\myvenv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install pygame torch scikit-learn
```

### 3. Run the game

```powershell
python game.py
```

## Controls

- `Arrow Keys` move the player

## Steps to run

### Run the game

```powershell
python game.py
```

### Train the model again

If you want to retrain the movement prediction model:

1. Run the game and play for a while so movement data is collected
2. Close the game window to save the collected data into `dataset.pkl`
3. Run the training script

```powershell
python train.py
```

This updates `movement_predictor.pth` with newly trained weights.
