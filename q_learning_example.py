# Q LEARNING ALGORITHM

import numpy as np

# R matrix (reward matrix where the rewards are stored)
R = np.matrix([ [-1,-1,-1,-1,0,-1],
                [-1,-1,-1,0,-1,100],
                [-1,-1,-1,0,-1,-1],
                [-1,0,0,-1,0,-1],
                [-1,0,0,-1,-1,100],
                [-1,0,-1,-1,0,100] ])
print(R)

# Q matrix for traversing among 6 states (0-5). Initially everywhere you have 0 (no memory)
Q= np.matrix(np.zeros([6,6]))
print(Q)

# Gamma (learning parameter)
gamma = 0.8

# Initial state (usually chosen at random)
initial_state = 1

# Function that returns all available actions for the state given as an argument
def available_actions(state):
    current_state_row = R[state,]
    av_act = np.where (current_state_row >=0)[1]
    return av_act

# Get available actions in the current state
available_act = available_actions(initial_state)
print("Available actions in current state:", available_act)

# Function to choose at random which action to perform within the range of all available actions for the current state
def sample_next_action(available_actions_range):
    next_action = int(np.random.choice(available_actions_range,1))
    return next_action

# Sample next action to be performed
action = sample_next_action(available_act)
print("Next action to perform: go to ",action)

# Function to update the Q matrix according to the path selected and the Q learning algorithm
def update (current_state, action, gamma):
    max_index = np.where(Q[action,] == np.max(Q[action]))[1]
    if max_index.shape[0] >1:
        max_index = int(np.random.choice(max_index, size=1))
    else:
        max_index = int(max_index)
    max_value = Q[action,max_index]

    # Q learning formula
    Q[current_state,action] = R[current_state,action] + gamma * max_value

# Update Q matrix
update(initial_state,action,gamma)

# Training phase
#Train over 10 000 iterations(re-iterate the process above)
for i in range(10000):
    current_state = np.random.randint(0, int(Q.shape[0])) #
    available_act = available_actions(current_state)
    action = sample_next_action(available_act)
    update(current_state,action,gamma)

# Normalize the "trained"
#Q matrix
print("Trained Q matrix: ", Q/np.max(Q)*100)

# Testing
#Goal state = 5

# Calculate the best policy
current_state = 3 #choose a current state. If you want to play around, this is the the state you wanna change
steps = [current_state]

while current_state!= 5:
    next_step_index = np.where(Q[current_state,] == np.max(Q[current_state,]))[1]
    if next_step_index.shape[0]>1:
        next_step_index = int(np.random.choice(next_step_index, size=1))
    else:
        next_step_index = int(next_step_index)
    steps.append(next_step_index)
    current_state = next_step_index

# Print selected sequence of steps
print("Selected steps: ", steps)


# import numpy as np

# # R-Matrix (Belohnungsmatrix)
# R = np.array([
#     [-1, -1, -1, -1,  0,  -1],
#     [-1, -1, -1,  0, -1, 100],
#     [-1, -1, -1,  0, -1,  -1],
#     [-1,  0,  0, -1,  0,  -1],
#     [-1,  0,  0, -1, -1, 100],
#     [-1,  0, -1, -1,  0, 100]
# ])

# # Q-Matrix für 6 Zustände (0-5)
# Q = np.zeros((6, 6))

# gamma = 0.8
# initial_state = 1

# # Alle gültigen Aktionen für einen Zustand ermitteln
# def available_actions(state):
#     current_state_row = R[state]
#     av_act = np.where(current_state_row >= 0)[0]
#     return av_act

# available_act = available_actions(initial_state)
# print("Available actions in current state:", available_act)

# # Zufällige nächste Aktion auswählen
# def sample_next_action(available_actions_range):
#     return int(np.random.choice(available_actions_range))

# action = sample_next_action(available_act)
# print("Next action to perform: go to", action)

# # Q-Matrix aktualisieren
# def update(current_state, action, gamma):
#     max_index = np.where(Q[action] == np.max(Q[action]))[0]
#     if max_index.shape[0] > 1:
#         max_index = int(np.random.choice(max_index))
#     else:
#         max_index = int(max_index[0])
#     max_value = Q[action, max_index]

#     # Q-Learning-Formel
#     Q[current_state, action] = R[current_state, action] + gamma * max_value

# update(initial_state, action, gamma)

# # Trainingsphase (10.000 Iterationen)
# for i in range(10000):
#     current_state = np.random.randint(0, Q.shape[0])
#     available_act = available_actions(current_state)
#     action = sample_next_action(available_act)
#     update(current_state, action, gamma)

# print("Trained Q matrix:\n", np.round(Q / np.max(Q) * 100, 2))

# # Testphase (Zielzustand = 5)
# current_state = 3
# steps = [current_state]

# while current_state != 5:
#     next_step_index = np.where(Q[current_state] == np.max(Q[current_state]))[0]
#     if next_step_index.shape[0] > 1:
#         next_step_index = int(np.random.choice(next_step_index))
#     else:
#         next_step_index = int(next_step_index[0])
#     steps.append(next_step_index)
#     current_state = next_step_index

# print("Selected steps:", steps)