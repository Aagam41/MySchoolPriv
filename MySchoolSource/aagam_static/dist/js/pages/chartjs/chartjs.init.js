$(function () {
    "use strict";

	// Bar chart
	new Chart(document.getElementById("bar-chart"), {
		type: 'bar',
		data: {
		  labels: ["Mathematics", "Physics", "Chemistry", "Business Studies", "Economics"],
		  datasets: [
			{
			      label: "Overall Subject Grade ",
			      backgroundColor: "#6174d5",
			      data: [37, 93, 54, 74, 13]
			},
      {
            label: 'Assignments ',
            data: [50, 40, 90, 10, 76],
            backgroundColor: "#ff74d5",
            type: 'bar'
      },
      {
            label: 'Practicals ',
            data: [50, 48, 20, 60, 16],
            backgroundColor: "#a604da",
            type: 'bar'
      },
      {
            label: 'Unit Tests ',
            data: [70, 30, 80, 60, 36],
            backgroundColor: "#f21300",
            type: 'bar'
      },
      {
            label: 'Class Attentiveness ',
            data: [30, 60, 19, 45, 76],
            backgroundColor: "#1f045a",
            type: 'bar'
      }
		  ]
		},
		options: {
          legend: {display: true},
          title: {
            display: true,
            text: 'Grade obtained in Formative Assessments'
          },
          plugins: {
            datalabels: {display: false}
          }
        }
	});

	//Radar chart
  new Chart(document.getElementById("radar-chart"), {
    type: 'radar',
    data: {
      labels: ["Assignments", "Practicals", "Unit Tests", "Behavior", "Punctuality"],
      datasets: [
        {
          label: "Mathematics",
          backgroundColor: "#9a689d88",
          borderColor: "#673569",
          pointBackgroundColor: "#fff",
          pointBorderColor: "#673569",
          data: [13, 22, 21, 29, 15],
        },
        {
          label: "Physics",
          backgroundColor: "#aa689d88",
          borderColor: "#dd3569",
          pointBackgroundColor: "#fff",
          pointBorderColor: "#dd3569",
          data: [23, 12, 51, 79, 45],
        },
        {
          label: "Chemistry",
          backgroundColor: "#9add9d88",
          borderColor: "#67aa69",
          pointBackgroundColor: "#fff",
          pointBorderColor: "#67aa69",
          data: [43, 43, 11, 59, 45],
        },
        {
          label: "Business Studies",
          backgroundColor: "#9a68aa88",
          borderColor: "#6735dd",
          pointBackgroundColor: "#fff",
          pointBorderColor: "#6735dd",
          data: [87, 49, 91, 51, 55],
        },
        {
          label: "Economics",
          backgroundColor: "#00689d88",
          borderColor: "#6701f0",
          pointBackgroundColor: "#fff",
          pointBorderColor: "#6701f0",
          data: [56, 23, 68, 29, 92],
        },
      ],
      },
      options: {
        tooltips: {
          callbacks: {
            label: function(tooltipItem, data) {
              return data.datasets[tooltipItem.datasetIndex].label + ": " + tooltipItem.yLabel;
            }
          }
        },
        plugins: {
          datalabels: {display: false}
        }
      }
    });

    //bubble chart
    new Chart(document.getElementById("bubble-chart"), {
      type: 'bubble',
      data: {
        datasets: [
          {
            label: ['Mathematics'],
            data: [{
                x: 10,
                y: 13,
                r: 10
              }],
              backgroundColor: "#FF9966",
          },
          {
            label: ['Physics'],
            data: [{
                x: 40,
                y: 58,
                r: 30
              }],
              backgroundColor: "#009966"
          },
          {
            label: ['Chemistry'],
            data: [{
                x: 34,
                y: 58,
                r: 80
              }],
              backgroundColor: "#F33966"
          },
          {
            label: ['Business Studies'],
            data: [{
                x: 60,
                y: 4,
                r: 36
              }],
              backgroundColor: "#189ff6"
          },
          {
            label: ['Economics'],
            data: [{
                x: 20,
                y: 0,
                r: 10
              }],
              backgroundColor: "#035f50"
          }
        ]
      },
      options: {
        scales: {
          xAxes: [{
            ticks: {
              suggestedMin: 50,
              suggestedMax: 100
            }
          }],
          yAxes: [{
            ticks: {
              suggestedMin: 50,
              suggestedMax: 100
            }
          }]
        },
        plugins: {
          datalabels: {display: false}
        }
      }
    });

    // Bar chart
    new Chart(document.getElementById("bar-chart1"), {
      type: 'bar',
      data: {
        labels: ["<  1","1 - 2","3 - 4","5 - 9","10 - 14"],
        datasets: [
          {
            label: 'Employee',
            backgroundColor: "#e5f9e0",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Engineer',
            backgroundColor: "#a3f7b5",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#40c9a2",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#2f9c95",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#664147",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#4d415c",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#2f539a",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#406dbc",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Government',
            backgroundColor: "#a3bfe1",
            data: [12, 59, 5, 56, 58],
          },
          {
            label: 'Political parties',
            backgroundColor: "#e2e9f1",
            data: [12, 59, 5, 56, 58],
          }],
        },
        options: {
          tooltips: {
            displayColors: true,
            callbacks: {
              mode: 'x',
            },
          },
          scales: {
            xAxes: [
              {
                stacked: true,
                gridLines: {
                  display: false,
                }
              }],
            yAxes: [
              {
                stacked: true,
                ticks: {
                  beginAtZero: true,
                },
                type: 'linear',
              }]
            },
            responsive: true,
            maintainAspectRatio: false,
            legend: { position: 'bottom' },
          plugins: {
            datalabels: {display: false}
          }
        }
    });

});
