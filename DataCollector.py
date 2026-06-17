from collections import deque
class DataCollector:
    def __init__(self):
        self.data = []
        self.input_frame = 5
        self.target_frame = 10
        self.queue = deque(maxlen = 5)

    def collect(self, player):
        if self.data and self.data[-1]["player_x"] == player.x and self.data[-1]["player_y"] == player.y and self.data[-1]["player_vx"] == player.vx and self.data[-1]["player_vy"] == player.vy:
            return

        frame = {
            "frame no ": len(self.data),
            "player_x": player.x,
            "player_y": player.y,
            "player_vx": player.vx,
            "player_vy": player.vy,
        }

        self.data.append(frame)
        #for evaluation, we only send last five frames to the model for prediction for the future 10th frame
        self.queue.append(frame)

        
    def get_last_frames(self):
        if len(self.queue)<5:
            return None
        return list(self.queue)
    
    def create_dataset(self):
        
        lines = self.data
       
        xs = []
        ys = []

        #for each 5 historical frames, target is the 10th frame from the current frame
        #that is 0 to 4 input frames as a sigle training input then 9th frame is the target output for that training input
        for i in range(len(lines) - self.input_frame - self.target_frame):
            input_frames = lines[i:i+self.input_frame]
            target_frame = lines[i+self.input_frame+self.target_frame]
            # print(f"input_frames: {input_frames}, target_frame: {target_frame}")
            input_data = []
            for frame in input_frames:
                input_data.extend([frame['player_x'], frame['player_y'], frame['player_vx'], frame['player_vy']])
            target_data = [target_frame['player_x'] - input_frames[-1]['player_x'], target_frame['player_y'] - input_frames[-1]['player_y']]
            # target_data = [target_frame['player_x'], target_frame['player_y']]

            xs.append(input_data)
            ys.append(target_data)

        # print(len(xs), len(ys))
        # print(xs, ys)
        return xs, ys
    
    