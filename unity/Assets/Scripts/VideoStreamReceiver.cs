
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Networking;
using System.Collections;

public class VideoStreamReceiver : MonoBehaviour
{
    [Header("Camera Display")]
    public RawImage cameraView;

    [Header("Stream Settings")]
    public string streamURL = "http://10.42.0.96:5000/snapshot";
    public float refreshRate = 0.1f;

    private Texture2D cameraTexture;
    private bool isRunning = false;

    void Start()
    {
        Debug.Log("VIDEO RECEIVER STARTED");

        Debug.Log("CameraView: " +
            (cameraView != null ? "ASSIGNED" : "NULL"));

        Debug.Log("Stream URL: " + streamURL);

        if (cameraView == null)
        {
            Debug.LogError("CameraView is not assigned!");
            return;
        }

        isRunning = true;
        StartCoroutine(UpdateCameraStream());
    }

    IEnumerator UpdateCameraStream()
    {
        while (isRunning)
        {
            using (UnityWebRequest request =
                UnityWebRequestTexture.GetTexture(streamURL))
            {
                request.timeout = 5;

                yield return request.SendWebRequest();

                if (!isRunning)
                    yield break;

                if (request.result == UnityWebRequest.Result.Success)
                {
                    Debug.Log("VIDEO RECEIVED: HTTP " +
                        request.responseCode);

                    Texture2D newTexture =
                        DownloadHandlerTexture.GetContent(request);

                    if (newTexture != null)
                    {
                        Texture2D oldTexture = cameraTexture;

                        cameraTexture = newTexture;
                        cameraView.texture = cameraTexture;

                        if (oldTexture != null)
                            Destroy(oldTexture);
                    }
                }
                else
                {
                    Debug.LogWarning(
                        "Video error: " + request.error +
                        " | HTTP: " + request.responseCode
                    );
                }
            }

            yield return new WaitForSeconds(refreshRate);
        }
    }

    void OnDestroy()
    {
        isRunning = false;

        if (cameraTexture != null)
            Destroy(cameraTexture);
    }
}


