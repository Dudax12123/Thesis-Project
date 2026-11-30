import numpy as np
import matplotlib.pyplot as plt

from Plots import plot_state_utils as psu
from Input_File import simulation_parameters as sim_params
from Auxiliary import atmosphere as atm

def plot_aero_forces_over_time(time_steps, data, alpha_data=None, alpha_time_data=None,
                               save_path=None, show=False):
    """Lift and drag of the drag polar (Auxiliary.atmosphere.aero_forces) at the
    flown angle of attack. Without an alpha record, alpha = 0 (drag at C_D0)."""
    channels = psu.extract_state_channels(data)
    q = psu.compute_dynamic_pressure(channels['v'], channels['alt'])
    if alpha_data is not None and alpha_time_data is not None:
        alpha = psu.interpolate_to_time(alpha_time_data, alpha_data, time_steps)
    else:
        alpha = np.zeros_like(q)

    if sim_params.INCLUDE_DRAG:
        F_L, F_D = atm.aero_forces(q, alpha, include_lift=sim_params.INCLUDE_LIFT)
    else:
        F_L, F_D = q * 0.0, q * 0.0

    # Truncate at SECO — aero forces are negligible in vacuum coast
    idx = psu.cutoff_index(time_steps, psu.event_times().get('seco'))
    t_plot = time_steps[:idx]
    F_D_plot = F_D[:idx]
    F_L_plot = F_L[:idx]

    fig, ax = plt.subplots(figsize=(11, 6))
    if sim_params.INCLUDE_DRAG:
        ax.plot(t_plot, F_D_plot / 1000.0, linewidth=2.0, color='tab:red', label='Drag')
    if sim_params.INCLUDE_LIFT and sim_params.INCLUDE_DRAG:
        ax.plot(t_plot, F_L_plot / 1000.0, linewidth=2.0, color='tab:blue', label='Lift')
    ax.set_title('Aerodynamic Forces Over Time')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Force [kN]')
    ax.grid(True, alpha=0.3)
    psu.add_event_markers(ax)
    ax.legend()
    fig.tight_layout()

    if save_path is not None:
        fig.savefig(save_path, dpi=300, bbox_inches='tight')
    if show:
        plt.show(block=False)
    return fig
