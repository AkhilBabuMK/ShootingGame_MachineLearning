
import pickle
import torch
from model import MovementPredictor
from sklearn.model_selection import train_test_split


def load_data():
    with open("dataset.pkl", "rb") as f:
        xs, ys = pickle.load(f)

    xs_train, xs_test, ys_train, ys_test = train_test_split(xs, ys, test_size=0.2, random_state=42)

    xs_train = torch.tensor(xs_train, dtype=torch.float32)
    ys_train = torch.tensor(ys_train, dtype=torch.float32)
    xs_test = torch.tensor(xs_test, dtype=torch.float32)
    ys_test = torch.tensor(ys_test, dtype=torch.float32)

    return xs_train, ys_train, xs_test, ys_test

def train():
    xs_train, ys_train, xs_test, ys_test = load_data()
    model = MovementPredictor()
    for name, param in model.named_parameters():
        print(name, param.shape)
    criterion = torch.nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    for epoch in range(500):
        model.train()
        optimizer.zero_grad()

        outputs = model(xs_train)
        loss = criterion(outputs, ys_train)
        loss.backward()
        optimizer.step()

        if (epoch + 1) % 10 == 0:
            print(f"Epoch [{epoch+1}/100], Loss: {loss.item():.4f}")


    torch.save(model.state_dict(), "movement_predictor.pth")

if __name__ == "__main__":
    train()