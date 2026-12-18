
using UnityEngine;
using TMPro;
using UnityEngine.UI;
using System.Collections.Generic;

public class UAVDashboard : MonoBehaviour
{
    [Header("UI References")]
    public TMP_Text systemStatusText;
    public TMP_Text targetStatusText;
    public TMP_Text panAngleText;
    public TMP_Text tiltAngleText;

    [Header("Tracking Controls")]
    public TMP_Dropdown targetDropdown;
    public Button startButton;
    public Button stopButton;

    [Header("Communication")]
    public TCPReceiver tcpReceiver;

    private string selectedTarget = "bottle";
    private bool isTracking = false;

    void Start()
    {
        InitializeTargetDropdown();

        UpdateSystemStatus(false);
        UpdateTargetStatus(false);
        UpdatePanAngle(90);
        UpdateTiltAngle(90);

        startButton.onClick.AddListener(StartTracking);
        stopButton.onClick.AddListener(StopTracking);
    }

    void OnDestroy()
    {
        if (startButton != null)
            startButton.onClick.RemoveListener(StartTracking);

        if (stopButton != null)
            stopButton.onClick.RemoveListener(StopTracking);

        if (targetDropdown != null)
            targetDropdown.onValueChanged.RemoveListener(OnTargetChanged);
    }

    void InitializeTargetDropdown()
    {
        List<string> targets = new List<string>
        {
            "person",
            "bicycle",
            "car",
            "motorcycle",
            "bus",
            "truck",
            "bird",
            "cat",
            "dog",
            "horse",
            "sheep",
            "cow",
            "bottle",
            "cup",
            "chair",
            "laptop",
            "cell phone",
            "book",
            "backpack",
            "umbrella"
        };

        targetDropdown.ClearOptions();
        targetDropdown.AddOptions(targets);

        targetDropdown.value = targets.IndexOf("bottle");
        targetDropdown.RefreshShownValue();

        selectedTarget = targetDropdown.options[
            targetDropdown.value
        ].text;

        targetDropdown.onValueChanged.AddListener(OnTargetChanged);
    }

    void OnTargetChanged(int index)
    {
        selectedTarget = targetDropdown.options[index].text;

        if (isTracking)
        {
            tcpReceiver?.QueueCommand("TARGET," + selectedTarget);

            targetStatusText.text =
                "TARGET: " + selectedTarget.ToUpper() + " | TRACKING";
        }
        else
        {
            targetStatusText.text =
                "SELECTED TARGET: " + selectedTarget.ToUpper();
        }

        Debug.Log("Selected target: " + selectedTarget);
    }

    public void StartTracking()
    {
        if (tcpReceiver == null)
        {
            Debug.LogError("TCPReceiver is not assigned!");
            return;
        }

        tcpReceiver.QueueCommand("TARGET," + selectedTarget);
        tcpReceiver.QueueCommand("START");

        isTracking = true;

        targetStatusText.text =
            "TARGET: " + selectedTarget.ToUpper() + " | STARTING";

        Debug.Log("START TRACKING: " + selectedTarget);
    }

    public void StopTracking()
    {
        if (tcpReceiver == null)
        {
            Debug.LogError("TCPReceiver is not assigned!");
            return;
        }

        tcpReceiver.QueueCommand("STOP");

        isTracking = false;
        targetStatusText.text = "TRACKING STOPPED";

        Debug.Log("STOP TRACKING");
    }

    public void UpdateSystemStatus(bool connected)
    {
        systemStatusText.text = connected
            ? "SYSTEM: CONNECTED"
            : "SYSTEM: DISCONNECTED";
    }

    public void UpdateTargetStatus(bool detected)
    {
        if (detected)
        {
            targetStatusText.text =
                "TARGET: " + selectedTarget.ToUpper() + " | DETECTED";
        }
        else
        {
            targetStatusText.text =
                "TARGET: " + selectedTarget.ToUpper() + " | NOT DETECTED";
        }
    }

    public void UpdatePanAngle(float angle)
    {
        panAngleText.text = $"PAN ANGLE: {angle:F0}°";
    }

    public void UpdateTiltAngle(float angle)
    {
        tiltAngleText.text = $"TILT ANGLE: {angle:F0}°";
    }
}

