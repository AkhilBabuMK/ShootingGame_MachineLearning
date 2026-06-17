from train import load_data
import torch
from model import MovementPredictor


model = MovementPredictor()
model.load_state_dict(torch.load("movement_predictor.pth"))
model.eval()
def test():
    _, _, xs_test, ys_test = load_data()

    

    with torch.no_grad():
        predictions = model(xs_test)
        print(predictions)
        loss = torch.nn.MSELoss()(predictions, ys_test)
        print(f"Test Loss: {loss.item():.4f}")

#result 

def real_time_inference(last_five_frames):
    if last_five_frames is None:
        return None

    input_data = []
    for frame in last_five_frames:
        input_data.extend([frame['player_x'], frame['player_y'], frame['player_vx'], frame['player_vy']])
    
    input_tensor = torch.tensor([input_data], dtype=torch.float32)
    with torch.no_grad():
        prediction = model(input_tensor)
    
    print(f"Real-time Prediction: {prediction.numpy()[0]}")
    return prediction.numpy()[0]    

