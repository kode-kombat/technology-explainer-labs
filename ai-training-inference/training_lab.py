"""Original CPU PyTorch experiment. Tiny numerical predictor, not a chatbot."""
import hashlib
import json
from pathlib import Path
import torch

torch.set_num_threads(2)
torch.manual_seed(2026)
model = torch.nn.Linear(2, 1, bias=False, dtype=torch.float64)
with torch.no_grad():
    model.weight.zero_()
# Two explicitly numerical features: x and an adjustment/context input.
# The target rule is authored here. These are not language-model embeddings.
x = torch.tensor([[a, c] for a in [-1., 0., 1.] for c in [-1., 0., 1.]], dtype=torch.float64)
y = 2*x[:, :1] + x[:, 1:]
optimizer = torch.optim.SGD(model.parameters(), lr=0.2)
loss_fn = torch.nn.MSELoss()
def state():
    return hashlib.sha256(b''.join(p.detach().contiguous().numpy().tobytes()
                                  for p in model.parameters())).hexdigest()

initial = state()
optimizer.zero_grad()
loss = loss_fn(model(x), y)
initial_loss = loss.item()
after_forward = state()
assert after_forward == initial  # Calculating the loss did not update parameters.
loss.backward()
after_backward = state()
initial_gradients = {name: parameter.grad.detach().tolist() for name, parameter in model.named_parameters()}
assert after_backward == initial  # Gradients exist; parameters are not updated yet.
# A second backward accumulates gradients; it still does not update parameters.
loss_fn(model(x), y).backward()
accumulated_gradients = {name: parameter.grad.detach().tolist() for name, parameter in model.named_parameters()}
assert state() == initial
for name, parameter in model.named_parameters():
    assert torch.allclose(parameter.grad, 2*torch.tensor(initial_gradients[name], dtype=torch.float64))
# Reset/recompute so the first measured optimizer update uses one batch gradient.
optimizer.zero_grad()
loss_fn(model(x), y).backward()
optimizer.step()
after_step = state()
first_step_weights = model.weight.detach().tolist()
first_step_loss = loss_fn(model(x), y).item()
assert after_step != initial
trace = [{'step': 1, 'loss_before_step': initial_loss, 'loss_after_step': first_step_loss, 'weights_after': model.weight.detach().tolist()}]
for iteration in range(2, 101):
    optimizer.zero_grad()
    loss = loss_fn(model(x), y)
    loss.backward()
    optimizer.step()
    if iteration in [2, 5, 10, 25, 50, 100]:
        trace.append({'step': iteration, 'loss_before_step': loss.item(),
                      'loss_after_step': loss_fn(model(x), y).item(),
                      'weights_after': model.weight.detach().tolist()})
model.eval()
trained = state()
with torch.no_grad():
    queries = torch.tensor([[2., 0.], [2., 1.], [2., -1.]], dtype=torch.float64)
    outputs = model(queries).flatten().tolist()
    repeat = model(queries).flatten().tolist()
    final_loss = loss_fn(model(x), y).item()
after_inference = state()
assert trained == after_inference and outputs == repeat
assert all(abs(a-b) < 1e-9 for a, b in zip(outputs, [4., 5., 3.]))
assert final_loss < 1e-18
# Boundary: eval() alone is not a protection against intentional optimizer updates.
saved = {k: v.detach().clone() for k, v in model.state_dict().items()}
optimizer.zero_grad()
loss_fn(model(torch.tensor([[0., 1.]], dtype=torch.float64)),
        torch.tensor([[3.]], dtype=torch.float64)).backward()
optimizer.step()
assert state() != trained and model.training is False
updated_while_eval = state()
eval_update_weights = model.weight.detach().tolist()
with torch.no_grad():
    eval_update_output = model(torch.tensor([[2., 1.]], dtype=torch.float64)).item()
    eval_update_training_example_output = model(torch.tensor([[0., 1.]], dtype=torch.float64)).item()
model.load_state_dict(saved)
assert state() == trained
print(json.dumps({'torch': torch.__version__, 'device': 'cpu', 'dtype': 'float64',
                  'model_scope': 'Original two-weight numerical predictor: output≈2*x+context_adjustment; not an LLM or evidence about any hosted product',
                  'parameter_names': [n for n, _ in model.named_parameters()],
                  'buffer_names': [n for n, _ in model.named_buffers()],
                  'initial_gradients': initial_gradients,
                  'second_backward_accumulated_gradients': accumulated_gradients,
                  'first_step_weights': first_step_weights,
                  'first_step_loss': first_step_loss,
                  'eval_update_weights': eval_update_weights,
                  'eval_update_output_x2_c1': eval_update_output,
                  'eval_update_example_output_x0_c1': eval_update_training_example_output,
                  'initial_weights_sha256': initial, 'after_forward_sha256': after_forward,
                  'after_backward_sha256': after_backward,
                  'after_optimizer_step_sha256': after_step, 'training_trace': trace,
                  'trained_weights': model.weight.detach().tolist(), 'final_training_loss': final_loss,
                  'same_x_different_numeric_context_queries': queries.tolist(), 'outputs': outputs,
                  'weights_before_inference_sha256': trained, 'weights_after_inference_sha256': after_inference,
                  'eval_alone_did_not_prevent_explicit_update': updated_while_eval != trained,
                  'saved_weights_restored_exactly': state() == trained,
                  'limits': 'This controlled Linear forward is side-effect-free; no_grad does not promise arbitrary models cannot mutate buffers, and eval alone is not training prevention. No generalization or privacy claim.',
                  'hosted_calls': 0, 'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, indent=2))
